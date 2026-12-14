from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "submit-gate.py"
SPEC = importlib.util.spec_from_file_location("submit_gate", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
submit_gate = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = submit_gate
SPEC.loader.exec_module(submit_gate)


class SubmitGateTests(unittest.TestCase):
    def test_local_gate_order(self) -> None:
        names = [step.name for step in submit_gate.gate_steps("ci")]
        self.assertEqual(
            names,
            [
                "quality_no_binaries",
                "quality_repo_hygiene",
                "quality_docs_governance",
                "quality_cli_docs",
                "regression_native_check",
                "regression_extractability",
                "performance_baseline",
                "delivery_package",
            ],
        )

    def test_main_stops_after_first_failure(self) -> None:
        fail_result = {
            "name": "quality_repo_hygiene",
            "ok": False,
            "duration_ms": 1.0,
            "stdout": "",
            "stderr": "",
            "returncode": 1,
        }
        pass_result = {
            "name": "quality_no_binaries",
            "ok": True,
            "duration_ms": 1.0,
            "stdout": "",
            "stderr": "",
            "returncode": 0,
        }
        with mock.patch.object(submit_gate, "run_step", side_effect=[pass_result, fail_result]):
            rc = submit_gate.main(["--profile", "ci", "--json"])
        self.assertEqual(rc, 1)

    def test_json_output_shape(self) -> None:
        step_result = {
            "name": "quality_no_binaries",
            "ok": True,
            "duration_ms": 1.0,
            "stdout": "",
            "stderr": "",
            "returncode": 0,
        }
        stdout = io.StringIO()
        with mock.patch.object(submit_gate, "run_step", return_value=step_result):
            with contextlib.redirect_stdout(stdout):
                rc = submit_gate.main(["--profile", "ci", "--json"])
        payload = json.loads(stdout.getvalue())
        self.assertEqual(rc, 0)
        self.assertIn("ok", payload)
        self.assertIn("profile", payload)
        self.assertIn("returncode", payload)
        self.assertIn("steps", payload)
        self.assertIn("warnings", payload)
