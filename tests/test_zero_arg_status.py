"""Regression tests for zero-arg status quickstart UX."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evidence_gate.core import main


class TestZeroArgStatus(unittest.TestCase):
    def test_zero_arg_prints_quickstart_and_exits_zero(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main([])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("evidence-gate", out)
        self.assertIn("evidence-gate run -- pytest", out)

    def test_status_json_on_empty_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = str(Path(tmp) / "ledger.jsonl")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["status", "--ledger", ledger, "--json"])
            self.assertEqual(rc, 0)
            data = json.loads(buf.getvalue())
            self.assertEqual(data["decision"], "STATUS")
            self.assertEqual(data["entries"], 0)


if __name__ == "__main__":
    unittest.main()
