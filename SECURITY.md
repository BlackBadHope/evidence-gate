# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `0.1.x` | Yes (`0.1.2`+ recommended) |
| `< 0.1.2` | No — please upgrade to `0.1.2`+ |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for suspected security vulnerabilities.

Instead, report vulnerabilities privately via **GitHub Security Advisories** ("Report a vulnerability" on the repository's **Security** tab) at:

- <https://github.com/BlackBadHope/evidence-gate/security/advisories/new>

Include the affected version, OS/environment, reproduction steps or minimal PoC, and potential impact. We aim to acknowledge reports within 72 hours and coordinate a fix before public disclosure.

## Package Supply-Chain Notice

- The official PyPI distribution for this repository is **`integrity-evidence-gate`** (published by `BlackBadHope` via Trusted Publishing / OIDC).
- **Do NOT run `pip install evidence-gate`** — that unscoped PyPI package name belongs to an unrelated third party.

## Security Boundaries

- **Zero Shell Execution**: Commands are always executed with `shell=False` and explicit argv lists.
- **Exclusive Concurrency Leases**: File leases use cross-platform `O_CREAT | O_EXCL` with stale-lock recovery and atomic JSON persistence.
- **Explicit Artifact Boundary**: SHA-256 digest-bound PASS reuse hashes declared `--artifact` paths + environment fingerprint + argv. For tests depending on mutable external state, pass config files as `--artifact` or configure `--freshness ttl` / `--freshness volatile`.
