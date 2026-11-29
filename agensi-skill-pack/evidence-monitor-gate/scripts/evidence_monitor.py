#!/usr/bin/env python3
"""Self-contained rate-limited, loop-breaking monitor gate (Python 3.10+ stdlib only)."""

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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
POLICY_VERSION = 1


class PolicyError(RuntimeError):
    """Execution violates monitor policy."""


class BusyError(RuntimeError):
    """Equivalent monitor sample is already active."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value: str) -> float:
    norm = value.strip()
    if norm.endswith("Z"):
        norm = norm[:-1] + "+00:00"
    parsed = datetime.fromisoformat(norm)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def json_digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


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


def write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    ensure_private_dir(path.parent)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    make_private(tmp)
    os.replace(tmp, path)
    make_private(path)


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        val = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return None
    return val if isinstance(val, dict) else None


def safe_slug(value: str, limit: int = 48) -> str:
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", value).strip("-._")
    return (slug or "evidence")[:limit]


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
            raise BusyError(f"equivalent monitor sample is active: {self.path}") from exc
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


def emit_summary(value: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(value, ensure_ascii=False, sort_keys=True))
        return
    order = (
        "decision", "status", "monitor", "executed", "command_calls",
        "sample", "unchanged", "stop_recommended", "duration_seconds",
        "key", "log", "next_in_seconds",
    )
    parts = []
    for k in order:
        if k in value and value[k] is not None:
            v = str(value[k]).lower() if isinstance(value[k], bool) else str(value[k])
            parts.append(f"{k}={v}")
    print("evidence " + " ".join(parts))


def observe_gate(args: argparse.Namespace) -> int:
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
    if args.min_interval_seconds < 0:
        raise PolicyError("--min-interval-seconds must be non-negative")
    if args.max_unchanged <= 0:
        raise PolicyError("--max-unchanged must be positive")

    deadline_epoch = parse_utc(args.deadline_utc)
    now = time.time()
    if now >= deadline_epoch:
        emit_summary(
            {
                "decision": "STOP_DEADLINE",
                "status": "stopped",
                "monitor": args.monitor_id,
                "executed": 0,
                "command_calls": 0,
            },
            args.json,
        )
        return 0

    env_digest = json_digest(
        {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
            "cwd": os.path.normpath(str(cwd.absolute())),
        }
    )
    cmd_digest = json_digest(command)
    monitor_key = json_digest(
        {
            "policy_version": POLICY_VERSION,
            "monitor_id": args.monitor_id,
            "environment_digest": env_digest,
            "command_digest": cmd_digest,
        }
    )
    state_dir = Path(args.state_dir).expanduser().absolute()
    logs_dir = Path(args.logs_dir).expanduser().absolute()
    ledger = Path(args.ledger).expanduser().absolute()
    state_name = f"{safe_slug(args.monitor_id)}-{json_digest(args.monitor_id)[:10]}"
    state_path = state_dir / f"{state_name}.json"
    lock_path = state_dir / "locks" / f"{state_name}.lock"

    with FileLease(lock_path, args.lock_stale_seconds):
        state = read_json(state_path) or {}
        if state.get("monitor_key") != monitor_key:
            state = {}
        last_epoch = state.get("last_sample_epoch")
        if (
            not args.force
            and isinstance(last_epoch, (int, float))
            and now - float(last_epoch) < args.min_interval_seconds
        ):
            next_in = max(0, int(args.min_interval_seconds - (now - float(last_epoch)) + 0.999))
            emit_summary(
                {
                    "decision": "SKIP_TOO_SOON",
                    "status": "rate-limited",
                    "monitor": args.monitor_id,
                    "executed": 0,
                    "command_calls": 0,
                    "sample": state.get("sample_count", 0),
                    "unchanged": state.get("unchanged_count", 0),
                    "next_in_seconds": next_in,
                },
                args.json,
            )
            return 0

        started = time.monotonic()
        completed = subprocess.run(
            command, cwd=cwd, check=False, capture_output=True, text=True, errors="replace", shell=False
        )
        duration = time.monotonic() - started
        combined = completed.stdout + "\n" + completed.stderr + f"\nexit_code={completed.returncode}\n"
        out_digest = sha256_bytes(combined.encode("utf-8", errors="replace"))
        same = state.get("output_digest") == out_digest and bool(state)
        unchanged = int(state.get("unchanged_count", 0)) + 1 if same else 0
        samples = int(state.get("sample_count", 0)) + 1
        stop_rec = unchanged >= args.max_unchanged
        status = "pass" if completed.returncode == 0 else "fail"
        decision = "STOP_UNCHANGED" if stop_rec else ("SAMPLED" if completed.returncode == 0 else "SAMPLED_FAIL")
        label = Path(command[0]).name
        log_path = logs_dir / (
            f"monitor-{state_name}-sample-{samples:04d}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.log"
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
        write_json_atomic(
            state_path,
            {
                "schema_version": SCHEMA_VERSION,
                "policy_version": POLICY_VERSION,
                "monitor_id": args.monitor_id,
                "monitor_key": monitor_key,
                "deadline_utc": args.deadline_utc,
                "last_sample_utc": utc_now(),
                "last_sample_epoch": time.time(),
                "output_digest": out_digest,
                "sample_count": samples,
                "unchanged_count": unchanged,
                "stop_recommended": stop_rec,
                "last_status": status,
                "last_log_path": str(log_path),
            },
        )
        append_jsonl(
            ledger,
            {
                "schema_version": SCHEMA_VERSION,
                "policy_version": POLICY_VERSION,
                "record_id": uuid.uuid4().hex,
                "completed_utc": utc_now(),
                "completed_epoch": time.time(),
                "decision": decision.lower(),
                "status": status,
                "monitor_id": args.monitor_id,
                "monitor_key": monitor_key,
                "reason": args.reason,
                "force_reason": args.force_reason if args.force else None,
                "sample_count": samples,
                "unchanged_count": unchanged,
                "output_digest": out_digest,
                "command_digest": cmd_digest,
                "duration_seconds": round(duration, 6),
                "log_path": str(log_path),
            },
        )
        emit_summary(
            {
                "decision": decision,
                "status": status,
                "monitor": args.monitor_id,
                "executed": 1,
                "command_calls": 1,
                "sample": samples,
                "unchanged": unchanged,
                "stop_recommended": stop_rec,
                "duration_seconds": round(duration, 3),
                "key": monitor_key[:12],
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
    parser = argparse.ArgumentParser(description="Rate-limited, loop-breaking monitor gate.")
    parser.add_argument("--monitor-id", required=True)
    parser.add_argument("--reason", required=True)
    parser.add_argument("--deadline-utc", required=True)
    parser.add_argument("--min-interval-seconds", type=int, default=60)
    parser.add_argument("--max-unchanged", type=int, default=3)
    parser.add_argument("--cwd", default=os.getcwd())
    parser.add_argument("--state-dir", default=str(root / "monitors"))
    parser.add_argument("--ledger", default=str(root / "ledger.jsonl"))
    parser.add_argument("--logs-dir", default=str(root / "logs"))
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--force-reason")
    parser.add_argument("--lock-stale-seconds", type=int, default=3600)
    parser.add_argument("--failure-tail-lines", type=int, default=12)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(observe_gate(args))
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
