"""Storage, SHA-256 artifact hashing, atomic JSON/JSONL I/O, and file leasing."""

from __future__ import annotations

import hashlib
import json
import os
import platform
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
    {
        ".evidence-gate",
        ".git",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "node_modules",
    }
)


class PolicyError(RuntimeError):
    """The requested execution does not satisfy the evidence policy."""


class BusyError(RuntimeError):
    """An equivalent evidence execution is already active."""


def default_state_root() -> Path:
    raw = os.environ.get("EVIDENCE_GATE_HOME") or "~/.evidence-gate"
    return Path(raw).expanduser()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value: str) -> float:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def json_digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return sha256_bytes(encoded)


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
    payload = (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")
    flags = os.O_APPEND | os.O_CREAT | os.O_WRONLY
    descriptor = os.open(path, flags, 0o600)
    try:
        os.write(descriptor, payload)
    finally:
        os.close(descriptor)
    make_private(path)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                value = json.loads(line)
            except (json.JSONDecodeError, TypeError):
                continue
            if isinstance(value, dict):
                records.append(value)
    return records


def write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    ensure_private_dir(path.parent)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    make_private(temporary)
    os.replace(temporary, path)
    make_private(path)


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def update_hash_from_file(hasher: Any, path: Path, label: str) -> None:
    hasher.update(b"FILE\0")
    hasher.update(label.encode("utf-8", errors="surrogateescape"))
    hasher.update(b"\0")
    if path.is_symlink():
        hasher.update(b"SYMLINK\0")
        hasher.update(os.readlink(path).encode("utf-8", errors="surrogateescape"))
        return
    stat = path.stat()
    hasher.update(str(stat.st_size).encode("ascii"))
    hasher.update(b"\0")
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)


def hash_artifacts(
    raw_paths: Iterable[str], exclude_paths: Iterable[Path] = ()
) -> tuple[str, int]:
    """Compute a deterministic, symlink-safe SHA-256 digest over files and directories."""
    hasher = hashlib.sha256()
    file_count = 0
    excluded = {
        os.path.normpath(str(Path(path).expanduser().absolute()))
        for path in exclude_paths
    }
    normalized_roots = sorted(
        {os.path.normpath(str(Path(raw).expanduser().absolute())) for raw in raw_paths}
    )
    for norm_root in normalized_roots:
        root = Path(norm_root)
        if not root.exists() and not root.is_symlink():
            raise PolicyError(f"artifact does not exist: {root}")
        hasher.update(b"ROOT\0")
        hasher.update(str(root).encode("utf-8", errors="surrogateescape"))
        hasher.update(b"\0")
        if root.is_file() or root.is_symlink():
            update_hash_from_file(hasher, root, root.name)
            file_count += 1
            continue
        for directory, dirnames, filenames in os.walk(root, followlinks=False):
            directory_path = Path(directory)
            dirnames[:] = sorted(
                name
                for name in dirnames
                if name not in IGNORED_NAMES
                and os.path.normpath(str(directory_path / name)) not in excluded
            )
            for name in list(dirnames):
                candidate = directory_path / name
                if candidate.is_symlink():
                    relative = candidate.relative_to(root).as_posix()
                    update_hash_from_file(hasher, candidate, relative)
                    file_count += 1
                    dirnames.remove(name)
            for name in sorted(filenames):
                if name in IGNORED_NAMES:
                    continue
                candidate = directory_path / name
                if os.path.normpath(str(candidate)) in excluded:
                    continue
                relative = candidate.relative_to(root).as_posix()
                update_hash_from_file(hasher, candidate, relative)
                file_count += 1
    return hasher.hexdigest(), file_count


def environment_fingerprint(cwd: Path) -> tuple[str, dict[str, str]]:
    """Hash host OS, architecture, Python minor version, and working directory."""
    value = {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "cwd": os.path.normpath(str(cwd.absolute())),
    }
    return json_digest(value), value


class FileLease:
    """Exclusive O_CREAT|O_EXCL file lock with stale-lock reclamation."""

    def __init__(self, path: Path, stale_seconds: int) -> None:
        self.path = path
        self.stale_seconds = stale_seconds
        self.acquired = False

    def __enter__(self) -> FileLease:
        ensure_private_dir(self.path.parent)
        if self.path.exists():
            try:
                age = time.time() - self.path.stat().st_mtime
                if age > self.stale_seconds:
                    self.path.unlink()
            except OSError:
                pass
        try:
            descriptor = os.open(
                self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
            )
        except FileExistsError as exc:
            raise BusyError(
                f"equivalent evidence execution is active: {self.path}"
            ) from exc
        try:
            os.write(
                descriptor,
                json.dumps({"pid": os.getpid(), "started_utc": utc_now()}).encode(
                    "utf-8"
                ),
            )
        finally:
            os.close(descriptor)
        make_private(self.path)
        self.acquired = True
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self.acquired:
            try:
                self.path.unlink()
            except FileNotFoundError:
                pass
