---
name: evidence-test-gate
description: SHA-256 digest-bound test execution cache for autonomous AI coding agents. Hashes watched artifacts, environment, and command argv so unchanged passing suites return SKIP_CACHED_PASS with zero command calls, while failures and 1-byte edits automatically invalidate and print compact failure tails.
---

# Evidence Test Gate

Use this skill to eliminate redundant test runs and raw log floods during autonomous coding loops. Every test command is bound to a SHA-256 evidence key over its watched artifacts, host environment, and exact argv.

## Quickstart (Zero-Friction 1-Liner)

Linux / macOS (`bash`):

```bash
# 1-line usage: defaults to --kind targeted, --reason cli-run, auto --suite-id, and current directory as artifact
python3 scripts/evidence_test.py -- pytest

# Optional leading `run` subcommand is also accepted seamlessly
python3 scripts/evidence_test.py run -- pytest
```

Windows (`pwsh 7`):

```powershell
# 1-line usage: same zero-flag defaults on Windows PowerShell 7
python scripts\evidence_test.py -- pytest

# Optional leading `run` subcommand
python scripts\evidence_test.py run -- pytest
```

First run executes and prints `decision=EXECUTED`; an immediate repeat with unchanged files prints `decision=SKIP_CACHED_PASS command_calls=0`.

## Evidence Budget Workflow (E0-E4)

1. Start with the smallest proving gate (`static` -> `targeted` -> `impacted` -> `smoke`/`replay` -> `full`).
2. Narrow the cache boundary when needed with explicit `--artifact` paths (otherwise the current working directory is hashed, excluding `.git`, `.venv`, caches, and gate state).
3. Never rerun an identical passing check without a code change or an explicit `--force --force-reason "..."`.
4. Read only the compact 1-line summary (or `failure_tail:` on failure) instead of dumping full test logs into context.

## Self-Contained Script Usage

Run `scripts/evidence_test.py` (Python 3.10+ stdlib only, zero network calls, `shell=False`):

```bash
# Zero-flag quick check (defaults: --kind targeted, --reason cli-run, auto --suite-id, --artifact <cwd>)
python3 scripts/evidence_test.py -- python3 -m unittest

# Full explicit form: narrow watched artifacts and attach audit metadata
python3 scripts/evidence_test.py \
  --kind targeted \
  --suite-id unit-auth \
  --reason "verify parser edge case" \
  --artifact src/auth \
  --artifact tests/test_auth.py \
  -- python3 -m unittest tests/test_auth.py

# Time-bounded cache (re-run after 300 seconds even if files match)
python3 scripts/evidence_test.py \
  --kind smoke \
  --suite-id staging-smoke \
  --reason "freshness-bounded smoke check" \
  --artifact scripts/smoke.py \
  --freshness ttl --ttl-seconds 300 \
  -- python3 scripts/smoke.py

# Force a fresh run with mandatory audit reason
python3 scripts/evidence_test.py \
  --kind targeted \
  --suite-id unit-auth \
  --reason "reverify after env change" \
  --artifact src/auth \
  --force --force-reason "external dependency upgraded" \
  -- python3 -m unittest tests/test_auth.py
```

## Policy Guardrails & Exit Codes

- **Exit `0`:** Command passed or `SKIP_CACHED_PASS` reused from the append-only JSONL ledger.
- **Exit `2`:** Policy violation (nonexistent `--artifact`, `--force` without `--force-reason`, non-positive `--ttl-seconds`, invalid `--cwd`, or missing command after `--`).
- **Exit `75`:** `SKIP_BUSY` because another process holds the exclusive `O_CREAT | O_EXCL` file lease for the same evidence key.
- **Non-zero command exit:** Never cached; full output saved to a private `0o600` log file and only the last `--failure-tail-lines` lines are printed.

## State Storage & Isolation

- By default, ledger and failure logs are stored under `~/.evidence-gate/`.
- Pass `--ledger <path>` and `--logs-dir <dir>` to isolate runs in temporary or CI workspaces.
- To reset cleanly to zero, remove `~/.evidence-gate/` (or your custom `--ledger` / `--logs-dir`).
