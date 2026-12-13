#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
from dataclasses import dataclass


ROOT = pathlib.Path(__file__).resolve().parents[1]
CHECK_NO_BINARIES = ROOT / "scripts" / "check_no_binaries.py"
REPO_HYGIENE = ROOT / "scripts" / "repo-hygiene-gate.py"
DOCS_AUDIT = ROOT / "scripts" / "docs-audit.py"
NATIVE_CHECK = ROOT / "scripts" / "native-check.sh"
EXTRACTABILITY_CHECK = ROOT / "scripts" / "extractability-check.sh"
PERF_GATE = ROOT / "scripts" / "perf-gate.py"
DELIVERY_GATE = ROOT / "scripts" / "delivery-gate.py"
CLI_DOC_GATE = ROOT / "scripts" / "cli-doc-gate.py"


@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]
    cwd: pathlib.Path


def run_step(step: Step) -> dict:
    started = time.perf_counter()
    log_root = os.environ.get("PAFIO_GATE_LOG_DIR")
    log_dir = pathlib.Path(log_root) / step.name if log_root else None
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "command.json").write_text(
            json.dumps({"command": step.command, "cwd": str(step.cwd)}) + "\n"
        )
        env = dict(os.environ, PAFIO_GATE_LOG_DIR=str(log_dir))
        with (log_dir / "stdout.log").open("w") as stdout, (log_dir / "stderr.log").open("w") as stderr:
            proc = subprocess.run(step.command, cwd=step.cwd, env=env, stdout=stdout, stderr=stderr)
        (log_dir / "process.exit").write_text(f"{proc.returncode}\n")
        output = (log_dir / "stdout.log").read_text()
        errors = (log_dir / "stderr.log").read_text()
    else:
        proc = subprocess.run(step.command, cwd=step.cwd, capture_output=True, text=True)
        output, errors = proc.stdout, proc.stderr
    duration_ms = (time.perf_counter() - started) * 1000.0
    return {
        "name": step.name,
        "command": step.command,
        "cwd": str(step.cwd),
        "returncode": proc.returncode,
        "duration_ms": round(duration_ms, 3),
        "stdout": output,
        "stderr": errors,
        "ok": proc.returncode == 0,
    }


def gate_steps(profile: str) -> list[Step]:
    steps = [
        Step(
            "quality_no_binaries",
            [sys.executable, str(CHECK_NO_BINARIES), "--repo-root", str(ROOT), "--mode", "tracked"],
            ROOT,
        ),
        Step(
            "quality_repo_hygiene",
            [sys.executable, str(REPO_HYGIENE), "--repo-root", str(ROOT), "--mode", "tracked"],
            ROOT,
        ),
        Step("quality_docs_governance", [sys.executable, str(DOCS_AUDIT)], ROOT),
        Step(
            "quality_cli_docs",
            [sys.executable, str(CLI_DOC_GATE), "--json"],
            ROOT,
        ),
        Step("regression_native_check", [str(NATIVE_CHECK)], ROOT),
        Step("regression_extractability", [str(EXTRACTABILITY_CHECK)], ROOT),
        Step("performance_baseline", [sys.executable, str(PERF_GATE)], ROOT),
        Step("delivery_package", [sys.executable, str(DELIVERY_GATE)], ROOT),
    ]
    return steps


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="submit-gate.py")
    parser.add_argument("--profile", choices=["pre-push", "ci", "release"], default="pre-push")
    parser.add_argument("--json", action="store_true", help="emit machine-readable summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    steps = gate_steps(args.profile)
    results: list[dict] = []
    for step in steps:
        result = run_step(step)
        results.append(result)
        if not result["ok"]:
            break

    ok = all(result["ok"] for result in results)
    returncode = 0 if ok else 1
    payload = {
        "ok": ok,
        "profile": args.profile,
        "returncode": returncode,
        "warnings": [],
        "steps": results,
    }

    if args.json:
        sys.stdout.write(json.dumps(payload, sort_keys=True) + "\n")
    else:
        for result in results:
            status = "OK" if result["ok"] else "FAIL"
            sys.stdout.write(f"[{status}] {result['name']} ({result['duration_ms']} ms)\n")
            if result["stdout"].strip():
                sys.stdout.write(result["stdout"])
                if not result["stdout"].endswith("\n"):
                    sys.stdout.write("\n")
            if result["stderr"].strip():
                sys.stderr.write(result["stderr"])
                if not result["stderr"].endswith("\n"):
                    sys.stderr.write("\n")
        sys.stdout.write(f"submit gate {'passed' if ok else 'failed'} for profile={args.profile}\n")
    return returncode


if __name__ == "__main__":
    raise SystemExit(main())
