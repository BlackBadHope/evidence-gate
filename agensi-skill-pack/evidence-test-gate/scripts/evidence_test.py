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
IGNORED_NAMES = frozenset(
    {".evidence-gate", ".git", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".venv", "__pycache__", "node_modules"}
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


def update_hash_from_file(hasher: Any, path: Path, label: str) -> None:
    hasher.update(b"FILE\0" + label.encode("utf-8", errors="surrogateescape") + b"\0")
    if path.is_symlink():
        hasher.update(b"SYMLINK\0" + os.readlink(path).encode("utf-8", errors="surrogateescape"))
        return
    hasher.update(str(path.stat().st_size).encode("ascii") + b"\0")
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)


def hash_artifacts(raw_paths: Iterable[str], exclude_paths: Iterable[Path] = ()) -> tuple[str, int]:
    hasher = hashlib.sha256()
    file_count = 0
    excluded = {os.path.normpath(str(Path(p).expanduser().absolute())) for p in exclude_paths}
    roots = sorted({os.path.normpath(str(Path(raw).expanduser().absolute())) for raw in raw_paths})
    for norm_root in roots:
        root = Path(norm_root)
        if not root.exists() and not root.is_symlink():
            raise PolicyError(f"artifact does not exist: {root}")
        hasher.update(b"ROOT\0" + str(root).encode("utf-8", errors="surrogateescape") + b"\0")
        if root.is_file() or root.is_symlink():
            update_hash_from_file(hasher, root, root.name)
            file_count += 1
            continue
        for directory, dirnames, filenames in os.walk(root, followlinks=False):
            dir_path = Path(directory)
            dirnames[:] = sorted(
                name
                for name in dirnames
                if name not in IGNORED_NAMES and os.path.normpath(str(dir_path / name)) not in excluded
            )
            for name in list(dirnames):
                cand = dir_path / name
                if cand.is_symlink():
                    update_hash_from_file(hasher, cand, cand.relative_to(root).as_posix())
                    file_count += 1
                    dirnames.remove(name)
            for name in sorted(filenames):
                if name in IGNORED_NAMES:
                    continue
                cand = dir_path / name
                if os.path.normpath(str(cand)) in excluded:
                    continue
                update_hash_from_file(hasher, cand, cand.relative_to(root).as_posix())
                file_count += 1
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

    art_digest, art_files = hash_artifacts(artifacts, exclude_paths=(ledger, logs_dir, ledger.parent / "locks"))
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
