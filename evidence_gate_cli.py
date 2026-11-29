#!/usr/bin/env python3
"""Zero-install CLI shim: `python evidence_gate_cli.py <run|observe> ...`."""

from __future__ import annotations

import sys

from evidence_gate.core import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
