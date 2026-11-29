#!/usr/bin/env python3
"""Self-contained SHA-256 digest-bound test cache gate (Python 3.10+ stdlib only)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
import uuid
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
POLICY_VERSION = 1
STAT_CACHE_VERSION = 1
STAT_CACHE_RACY_NS = 10_000_000
IGNORED_NAMES = frozenset(
    {
        ".cache", ".evidence-gate", ".git", ".mypy_cache", ".next", ".nuxt",
        ".pytest_cache", ".ruff_cache", ".terraform", ".tox", ".venv", "__pycache__",
        "build", "coverage", "dist", "node_modules", "target", "vendor", "venv",
    }
)


class PolicyError(RuntimeError):
    """Execution violates evidence policy."""


class BusyError(RuntimeError):
    """Equivalent evidence execution is already active."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def json_digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def ensure_private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def make_private(path: Path) -> None:
    try:
        path.chmod(0o600)
    except OSError:
        pass


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    ensure_private_dir(path.parent)
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
    try:
        os.write(fd, payload)
    finally:
        os.close(fd)
    make_private(path)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                val = json.loads(line)
            except (json.JSONDecodeError, TypeError):
                continue
            if isinstance(val, dict):
                records.append(val)
    return records


def _sha256_file(path: Path) -> str:
    fh = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            fh.update(chunk)
    return fh.hexdigest()


def _load_stat_cache(path: Path) -> tuple[int, dict[str, dict[str, list[Any]]]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return 0, {}
    if not isinstance(raw, dict) or raw.get("schema_version") != STAT_CACHE_VERSION:
        return 0, {}
    wns, roots = raw.get("written_ns"), raw.get("roots")
    if not isinstance(wns, int) or not isinstance(roots, dict):
        return 0, {}
    return wns, {k: v for k, v in roots.items() if isinstance(k, str) and isinstance(v, dict)}


def _save_stat_cache(path: Path, roots: dict[str, dict[str, list[Any]]]) -> None:
    try:
        ensure_private_dir(path.parent)
        tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            body = json.dumps(
                {"schema_version": STAT_CACHE_VERSION, "written_ns": time.time_ns(), "roots": roots},
                ensure_ascii=False,
                separators=(",", ":"),
            )
            tmp.write_text(body, encoding="utf-8")
            make_private(tmp)
            os.replace(tmp, path)
            make_private(path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    except OSError:
        pass


def _hash_symlink(hasher: Any, path: Path, label: str) -> None:
    hasher.update(b"FILE\0" + label.encode("utf-8", errors="surrogateescape") + b"\0SYMLINK\0")
    hasher.update(os.readlink(path).encode("utf-8", errors="surrogateescape"))


def _hash_regular(
    hasher: Any, path: Path, label: str, st: os.stat_result,
    old: dict[str, list[Any]], new: dict[str, list[Any]], wns: int,
) -> bool:
    mtime_ns, size = st.st_mtime_ns, st.st_size
    c = old.get(label)
    rehashed = False
    if (
        isinstance(c, list) and len(c) == 3 and c[0] == mtime_ns and c[1] == size
        and isinstance(c[2], str) and len(c[2]) == 64 and wns > 0 and mtime_ns < wns - STAT_CACHE_RACY_NS
    ):
        fsha = c[2]
    else:
        fsha = _sha256_file(path)
        rehashed = True
    new[label] = [mtime_ns, size, fsha]
    hasher.update(b"FILE\0" + label.encode("utf-8", errors="surrogateescape") + b"\0")
    hasher.update(str(size).encode("ascii") + b"\0" + fsha.encode("ascii"))
    return rehashed


def hash_artifacts(
    raw_paths: Iterable[str], exclude_paths: Iterable[Path] = (), stat_cache_path: Path | None = None
) -> tuple[str, int]:
    default_root = Path(os.environ.get("EVIDENCE_GATE_HOME") or "~/.evidence-gate").expanduser()
    cpath = (stat_cache_path or (default_root / "stat_cache.json")).expanduser().absolute()
    wns, croots = _load_stat_cache(cpath)
    dirty = False
    hasher = hashlib.sha256()
    file_count = 0
    excluded = {os.path.normpath(str(Path(p).expanduser().absolute())) for p in exclude_paths}
    excluded.add(os.path.normpath(str(cpath)))
    roots = sorted({os.path.normpath(str(Path(raw).expanduser().absolute())) for raw in raw_paths})
    for norm_root in roots:
        root = Path(norm_root)
        if not root.exists() and not root.is_symlink():
            raise PolicyError(f"artifact does not exist: {root}")
        hasher.update(b"ROOT\0" + str(root).encode("utf-8", errors="surrogateescape") + b"\0")
        old_e, new_e = croots.get(norm_root, {}), {}
        if root.is_symlink():
            _hash_symlink(hasher, root, root.name)
            file_count += 1
        elif root.is_file():
            if _hash_regular(hasher, root, root.name, root.lstat(), old_e, new_e, wns):
                dirty = True
            file_count += 1
        else:
            stack: list[tuple[str, str]] = [(norm_root, "")]
            while stack:
                cur_dir, prefix = stack.pop()
                with os.scandir(cur_dir) as it:
                    entries = sorted(it, key=lambda e: e.name)
                subdirs: list[tuple[str, str]] = []
                dsyms: list[tuple[Path, str]] = []
                files: list[tuple[os.DirEntry[str], str]] = []
                for entry in entries:
                    if entry.name in IGNORED_NAMES or os.path.normpath(entry.path) in excluded:
                        continue
                    rel = f"{prefix}/{entry.name}" if prefix else entry.name
                    if entry.is_symlink():
                        if entry.is_dir(follow_symlinks=True):
                            dsyms.append((Path(entry.path), rel))
                        else:
                            files.append((entry, rel))
                    elif entry.is_dir(follow_symlinks=False):
                        subdirs.append((entry.path, rel))
                    else:
                        files.append((entry, rel))
                for sp, rel in dsyms:
                    _hash_symlink(hasher, sp, rel)
                    file_count += 1
                for fe, rel in files:
                    cp = Path(fe.path)
                    if fe.is_symlink():
                        _hash_symlink(hasher, cp, rel)
                    elif _hash_regular(hasher, cp, rel, fe.stat(follow_symlinks=False), old_e, new_e, wns):
                        dirty = True
                    file_count += 1
                for sd, sr in reversed(subdirs):
                    stack.append((sd, sr))
        if new_e != old_e:
            dirty = True
        croots[norm_root] = new_e
    if dirty:
        _save_stat_cache(cpath, croots)
    return hasher.hexdigest(), file_count


def environment_fingerprint(cwd: Path) -> tuple[str, dict[str, str]]:
    val = {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "cwd": os.path.normpath(str(cwd.absolute())),
    }
    return json_digest(val), val


class FileLease:
    def __init__(self, path: Path, stale_seconds: int) -> None:
        self.path = path
        self.stale_seconds = stale_seconds
        self.acquired = False

    def __enter__(self) -> FileLease:
        ensure_private_dir(self.path.parent)
        if self.path.exists():
            try:
                if time.time() - self.path.stat().st_mtime > self.stale_seconds:
                    self.path.unlink()
            except OSError:
                pass
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise BusyError(f"equivalent evidence execution is active: {self.path}") from exc
        try:
            os.write(fd, json.dumps({"pid": os.getpid(), "started_utc": utc_now()}).encode("utf-8"))
        finally:
            os.close(fd)
        make_private(self.path)
        self.acquired = True
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self.acquired:
            try:
                self.path.unlink()
            except FileNotFoundError:
                pass


def find_cached_pass(
    records: list[dict[str, Any]], evidence_key: str, freshness: str, ttl_seconds: int
) -> dict[str, Any] | None:
    if freshness == "volatile":
        return None
    now = time.time()
    for rec in reversed(records):
        if rec.get("evidence_key") != evidence_key or rec.get("status") != "pass":
            continue
        if freshness == "ttl":
            ts = rec.get("completed_epoch")
            if not isinstance(ts, (int, float)) or now - float(ts) > ttl_seconds:
                continue
        return rec
    return None


def parse_test_count(output: str) -> int | None:
    for pat in (r"\bRan\s+(\d+)\s+tests?\b", r"\b(\d+)\s+passed\b", r"\bTests run:\s*(\d+)\b"):
        match = re.search(pat, output, flags=re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def safe_slug(value: str, limit: int = 48) -> str:
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", value).strip("-._")
    return (slug or "evidence")[:limit]


def emit_summary(value: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(value, ensure_ascii=False, sort_keys=True))
        return
    order = (
        "decision", "status", "kind", "suite", "executed", "cached",
        "command_calls", "tests", "duration_seconds", "key", "log",
    )
    parts = [f"{k}={value[k]}" for k in order if k in value and value[k] is not None]
    print("evidence " + " ".join(parts))


def run_gate(args: argparse.Namespace) -> int:
    if args.force and not (args.force_reason or "").strip():
        raise PolicyError("--force requires a non-empty --force-reason")
    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise PolicyError("a command is required after --")
    cwd = Path(args.cwd).expanduser().absolute()
    if not cwd.is_dir():
        raise PolicyError(f"working directory does not exist: {cwd}")
    if args.freshness == "ttl" and args.ttl_seconds <= 0:
        raise PolicyError("--ttl-seconds must be positive with --freshness ttl")

    ledger = Path(args.ledger).expanduser().absolute()
    logs_dir = Path(args.logs_dir).expanduser().absolute()
    artifacts = list(args.artifact)
    if args.freshness != "volatile" and not artifacts:
        artifacts = [str(cwd)]

    cmd_digest = json_digest(command)
    args.kind = args.kind or "targeted"
    args.suite_id = (args.suite_id or "").strip() or f"auto-{cmd_digest[:10]}"
    args.reason = (args.reason or "").strip() or "cli-run"

    stat_cache = ledger.parent / "stat_cache.json"
    art_digest, art_files = hash_artifacts(
        artifacts,
        exclude_paths=(ledger, logs_dir, ledger.parent / "locks", stat_cache),
        stat_cache_path=stat_cache,
    )
    env_digest, env_info = environment_fingerprint(cwd)
    key = json_digest(
        {
            "policy_version": POLICY_VERSION,
            "kind": args.kind,
            "suite_id": args.suite_id,
            "artifact_digest": art_digest,
            "environment_digest": env_digest,
            "command_digest": cmd_digest,
        }
    )
    lock_path = ledger.parent / "locks" / f"{key}.lock"

    with FileLease(lock_path, args.lock_stale_seconds):
        cached = None if args.force else find_cached_pass(load_jsonl(ledger), key, args.freshness, args.ttl_seconds)
        if cached is not None:
            append_jsonl(
                ledger,
                {
                    "schema_version": SCHEMA_VERSION,
                    "policy_version": POLICY_VERSION,
                    "record_id": uuid.uuid4().hex,
                    "completed_utc": utc_now(),
                    "completed_epoch": time.time(),
                    "decision": "skipped_cached_pass",
                    "status": "cached",
                    "evidence_key": key,
                    "cached_record_id": cached.get("record_id"),
                    "kind": args.kind,
                    "suite_id": args.suite_id,
                    "reason": args.reason,
                },
            )
            emit_summary(
                {
                    "decision": "SKIP_CACHED_PASS",
                    "status": "pass",
                    "kind": args.kind,
                    "suite": args.suite_id,
                    "executed": 0,
                    "cached": 1,
                    "command_calls": 0,
                    "tests": cached.get("test_count"),
                    "duration_seconds": 0,
                    "key": key[:12],
                    "log": cached.get("log_path"),
                },
                args.json,
            )
            return 0

        started = time.monotonic()
        completed = subprocess.run(
            command, cwd=cwd, check=False, capture_output=True, text=True, errors="replace", shell=False
        )
        duration = time.monotonic() - started
        status = "pass" if completed.returncode == 0 else "fail"
        test_count = parse_test_count(completed.stdout + "\n" + completed.stderr)
        label = Path(command[0]).name
        log_path = logs_dir / (
            f"run-{safe_slug(args.suite_id)}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-"
            f"{key[:12]}-{uuid.uuid4().hex[:8]}.log"
        )
        ensure_private_dir(log_path.parent)
        log_path.write_text(
            f"schema_version={SCHEMA_VERSION}\ncreated_utc={utc_now()}\ncommand_label={label}\n"
            f"command_digest={cmd_digest}\nexit_code={completed.returncode}\n\n[stdout]\n"
            f"{completed.stdout}\n[stderr]\n{completed.stderr}",
            encoding="utf-8",
            errors="replace",
        )
        make_private(log_path)
        append_jsonl(
            ledger,
            {
                "schema_version": SCHEMA_VERSION,
                "policy_version": POLICY_VERSION,
                "record_id": uuid.uuid4().hex,
                "completed_utc": utc_now(),
                "completed_epoch": time.time(),
                "decision": "executed",
                "status": status,
                "exit_code": completed.returncode,
                "evidence_key": key,
                "kind": args.kind,
                "suite_id": args.suite_id,
                "reason": args.reason,
                "force_reason": args.force_reason if args.force else None,
                "freshness": args.freshness,
                "artifact_digest": art_digest,
                "artifact_files": art_files,
                "environment_digest": env_digest,
                "environment": env_info,
                "command_digest": cmd_digest,
                "command_label": label,
                "test_count": test_count,
                "duration_seconds": round(duration, 6),
                "log_path": str(log_path),
            },
        )
        emit_summary(
            {
                "decision": "EXECUTED",
                "status": status,
                "kind": args.kind,
                "suite": args.suite_id,
                "executed": 1,
                "cached": 0,
                "command_calls": 1,
                "tests": test_count,
                "duration_seconds": round(duration, 3),
                "key": key[:12],
                "log": str(log_path),
            },
            args.json,
        )
        if args.verbose:
            if completed.stdout:
                print(completed.stdout, end="" if completed.stdout.endswith("\n") else "\n")
            if completed.stderr:
                print(completed.stderr, end="" if completed.stderr.endswith("\n") else "\n")
        elif completed.returncode != 0 and args.failure_tail_lines > 0:
            tail = (completed.stdout + "\n" + completed.stderr).splitlines()[-args.failure_tail_lines :]
            if tail:
                print("failure_tail:")
                for line in tail:
                    print(line)
        return completed.returncode


def build_parser() -> argparse.ArgumentParser:
    root = Path(os.environ.get("EVIDENCE_GATE_HOME") or "~/.evidence-gate").expanduser()
    parser = argparse.ArgumentParser(description="SHA-256 digest-bound test execution gate.")
    parser.add_argument(
        "--kind", default="targeted", choices=("targeted", "impacted", "full", "replay", "smoke", "static")
    )
    parser.add_argument("--suite-id", default=None)
    parser.add_argument("--reason", default="cli-run")
    parser.add_argument("--artifact", action="append", default=[])
    parser.add_argument("--freshness", choices=("artifact", "ttl", "volatile"), default="artifact")
    parser.add_argument("--ttl-seconds", type=int, default=0)
    parser.add_argument("--cwd", default=os.getcwd())
    parser.add_argument("--ledger", default=str(root / "ledger.jsonl"))
    parser.add_argument("--logs-dir", default=str(root / "logs"))
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--force-reason")
    parser.add_argument("--lock-stale-seconds", type=int, default=21600)
    parser.add_argument("--failure-tail-lines", type=int, default=12)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    return parser


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] == "run":
        raw = raw[1:]
    args = build_parser().parse_args(raw)
    try:
        return int(run_gate(args))
    except PolicyError as exc:
        print(f"evidence decision=REJECTED status=policy-error error={exc}", file=sys.stderr)
        return 2
    except BusyError as exc:
        print(f"evidence decision=SKIP_BUSY status=busy error={exc}", file=sys.stderr)
        return 75
    except (OSError, ValueError) as exc:
        print(f"evidence decision=ERROR status=error error={exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
