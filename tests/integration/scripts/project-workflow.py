#!/usr/bin/env python3
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import tempfile


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def exercise(root: Path, pafio: Path, compiler: Path) -> None:
    env = dict(os.environ, PAFIO_HOME=str(root / "home"))
    project = root / "example"
    manifest = project / "pafio.toml"
    subprocess.run([pafio, "new", "local/example", "--bin"], cwd=root, env=env, check=True)
    with manifest.open("a", encoding="utf-8") as stream:
        stream.write('\n[[test]]\nname = "example_test"\npath = "src/main.styio"\n')

    doctor = subprocess.run(
        [pafio, "--json", "doctor", "--manifest-path", manifest, "--styio-bin", compiler],
        cwd=root, env=env, text=True, capture_output=True, check=True,
    )
    checks = json.loads(doctor.stdout)["checks"]
    discovery = next(item for item in checks if item["name"] == "styio")
    require(discovery["status"] == "ok", "doctor failed to report the selected compiler")

    def invoke(action: str, *flags: str, code: int = 0) -> dict:
        result = subprocess.run(
            [pafio, "--json", action, "--manifest-path", manifest, "--styio-bin", compiler, *flags],
            cwd=root, env=env, text=True, capture_output=True,
        )
        require(result.returncode == code, f"{action}: unexpected exit {result.returncode}")
        payload = json.loads(result.stderr if code else result.stdout)
        require(payload["command"] == action, f"{action}: wrong command in envelope")
        if code:
            require(payload["code"] == code, f"{action}: wrong error code")
            return payload
        require(payload["status"] == "succeeded", f"{action}: status mismatch")
        require(Path(payload["styio"]["binary"]) == compiler, f"{action}: explicit binary ignored")
        for field in ("compiler_version", "compiler_channel", "supported_compile_plan_versions"):
            require(payload["styio"][field] == discovery["detail"][field], f"{action}: discovery mismatch")
        path = Path(payload["plan"]["path"])
        require(path.resolve().is_relative_to(project.resolve()), f"{action}: plan outside project")
        plan = json.loads(path.read_text(encoding="utf-8"))
        require(plan["generated_by"]["tool"] == "pafio", f"{action}: wrong plan producer")
        require(plan["intent"] == action, f"{action}: wrong plan intent")
        return payload

    invoke("check", "--offline")
    lock = project / "pafio.lock"
    original = lock.read_bytes()
    first = invoke("build", "--locked")
    invoke("run", "--frozen")
    invoke("test", "--frozen")
    with ThreadPoolExecutor(max_workers=2) as pool:
        builds = list(pool.map(lambda _: invoke("build", "--frozen"), range(2)))
    plans = [build["plan"] for build in [first, *builds]]
    require(len({plan["path"] for plan in plans}) == len(plans), "shared invocation plan")
    require(len({plan["cache_key"] for plan in plans}) == 1, "unstable cache identity")
    require(lock.read_bytes() == original, "locked or frozen workflow changed the lock")
    manifest.unlink()
    error = invoke("build", "--offline", code=10)
    require(error["category"] == "ManifestError", "missing manifest not reported")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pafio-bin", type=Path, required=True)
    parser.add_argument("--styio-bin", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        exercise(Path(temp).resolve(), args.pafio_bin.resolve(), args.styio_bin.resolve())
