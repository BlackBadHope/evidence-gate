---
name: evidence-monitor-gate
description: Rate-limited, deadline-bounded monitor sampler with SHA-256 unchanged-output loop detection for autonomous AI coding agents. Stops infinite CI/deploy polling loops with SKIP_TOO_SOON, STOP_UNCHANGED, and STOP_DEADLINE decisions.
---

# Evidence Monitor Gate

Use this skill whenever an autonomous agent needs to watch a build, deployment, background job, or service rollout without burning tokens in a tight polling loop.

## Bounded Polling Invariants

1. **Rate limit (`--min-interval-seconds`):** Refuses to execute the probe again before the interval elapses, returning `SKIP_TOO_SOON` and `next_in_seconds`.
2. **Hard deadline (`--deadline-utc`):** Once UTC time reaches the deadline, returns `STOP_DEADLINE` with `command_calls=0`.
3. **Stuck-loop breaker (`--max-unchanged`):** Hashes combined stdout, stderr, and exit code with SHA-256. After `N` consecutive identical outputs, sets `decision=STOP_UNCHANGED` and `stop_recommended=true`.
4. **Concurrency & atomicity:** Exclusive `O_CREAT | O_EXCL` file lease (`exit 75` on overlap) plus atomic `os.replace` monitor state persistence and append-only JSONL audit ledger.

## Self-Contained Script Usage

Run `scripts/evidence_monitor.py` (Python 3.10+ stdlib only, zero network calls, `shell=False`):

```bash
# Sample at most once every 60 seconds; recommend stop after 3 identical outputs
python scripts/evidence_monitor.py \
  --monitor-id ci-build-42 \
  --reason "check build status" \
  --deadline-utc 2026-12-31T23:59:59Z \
  --min-interval-seconds 60 \
  --max-unchanged 3 \
  --json \
  -- python scripts/check_build.py

# Override rate limit with explicit audit trail
python scripts/evidence_monitor.py \
  --monitor-id ci-build-42 \
  --reason "manual re-check after runner restart" \
  --deadline-utc 2026-12-31T23:59:59Z \
  --force --force-reason "runner restarted manually" \
  -- python scripts/check_build.py
```

## Decision Codes

- `SAMPLED` / `SAMPLED_FAIL`: Probe ran and output differed (or unchanged count is still below `--max-unchanged`).
- `SKIP_TOO_SOON`: Minimum interval has not elapsed; wait `next_in_seconds`.
- `STOP_UNCHANGED`: Probe output has not changed for `--max-unchanged` consecutive samples — escalate or stop polling.
- `STOP_DEADLINE`: Deadline passed — stop polling immediately.
