#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile


ROOT_MANIFEST = """[pafio]
manifest-version = 1

[package]
name = "acme/app"
version = "0.1.0"
edition = "2026"

[build]
implicit-std = true

[lib]
path = "src/lib.styio"

[dependencies]
util = { package = "acme/util", path = "vendor/util" }
"""

UTIL_MANIFEST = """[pafio]
manifest-version = 1

[package]
name = "acme/util"
version = "0.2.0"
edition = "2026"

[build]
implicit-std = true

[lib]
path = "src/lib.styio"

[dependencies]
base = { package = "acme/base", path = "../base" }
"""

BASE_MANIFEST = """[pafio]
manifest-version = 1

[package]
name = "acme/base"
version = "0.3.0"
edition = "2026"

[build]
implicit-std = true

[lib]
path = "src/lib.styio"
"""

MISSING_DEP_MANIFEST = ROOT_MANIFEST.replace("vendor/util", "vendor/gone")


def write_file(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_path_graph_project(project: pathlib.Path) -> pathlib.Path:
    write_file(project / "pafio.toml", ROOT_MANIFEST)
    write_file(project / "vendor" / "util" / "pafio.toml", UTIL_MANIFEST)
    write_file(project / "vendor" / "base" / "pafio.toml", BASE_MANIFEST)
    return project / "pafio.toml"


class Runner:
    def __init__(self, pafio_bin: pathlib.Path, work_dir: pathlib.Path) -> None:
        self.pafio_bin = pafio_bin
        self.work_dir = work_dir
        self.failures: list[str] = []

    def run_cli(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        env = {key: value for key, value in os.environ.items() if not key.startswith("PAFIO_")}
        env["PAFIO_HOME"] = str(self.work_dir / "pafio-home")
        return subprocess.run(
            [str(self.pafio_bin), *args],
            capture_output=True,
            text=True,
            env=env,
        )

    def check(self, condition: bool, label: str, detail: str = "") -> bool:
        if not condition:
            self.failures.append(label if not detail else f"{label}: {detail}")
            return False
        return True

    def scenario_positive_path_graph(self) -> None:
        label = "positive-offline-path-graph"
        project = self.work_dir / label / "project"
        manifest = write_path_graph_project(project)
        manifest_arg = str(manifest)

        proc = self.run_cli(["sync", "--offline", "--manifest-path", manifest_arg])
        self.check(proc.returncode == 0, label, f"sync --offline exited {proc.returncode}: {proc.stderr.strip()}")
        self.check(
            "synced project dependencies for 3 package(s)" in proc.stdout,
            label,
            f"sync --offline stdout was {proc.stdout!r}",
        )

        lockfile = project / "pafio.lock"
        if self.check(lockfile.is_file(), label, "pafio.lock was not written"):
            lock_text = lockfile.read_text(encoding="utf-8")
            for needle in ('id = "workspace:acme/app@0.1.0"', 'id = "path:acme/util@0.2.0"', 'id = "path:acme/base@0.3.0"'):
                self.check(needle in lock_text, label, f"pafio.lock is missing {needle}")

        proc = self.run_cli(["sync", "--locked", "--offline", "--manifest-path", manifest_arg])
        self.check(proc.returncode == 0, label, f"sync --locked exited {proc.returncode}: {proc.stderr.strip()}")

        proc = self.run_cli(["tree", "--manifest-path", manifest_arg])
        self.check(proc.returncode == 0, label, f"tree exited {proc.returncode}: {proc.stderr.strip()}")
        for needle in ("workspace:acme/app@0.1.0", "path:acme/util@0.2.0", "path:acme/base@0.3.0"):
            self.check(needle in proc.stdout, label, f"tree stdout is missing {needle}")

        proc = self.run_cli(["--json", "metadata", "--locked", "--manifest-path", manifest_arg])
        if self.check(proc.returncode == 0, label, f"metadata --locked exited {proc.returncode}: {proc.stderr.strip()}"):
            try:
                payload = json.loads(proc.stdout)
            except json.JSONDecodeError as error:
                self.check(False, label, f"metadata stdout is not JSON: {error}")
            else:
                self.check(
                    payload.get("lock", {}).get("package_count") == 3,
                    label,
                    "metadata lock.package_count is not 3",
                )
                self.check(
                    payload.get("resolution", {}).get("schema_version") == 1,
                    label,
                    "metadata resolution.schema_version is not 1",
                )

    def scenario_missing_path_dependency(self) -> None:
        label = "negative-missing-path-dependency"
        project = self.work_dir / label / "project"
        write_file(project / "pafio.toml", MISSING_DEP_MANIFEST)

        proc = self.run_cli(["sync", "--offline", "--manifest-path", str(project / "pafio.toml")])
        self.check(proc.returncode != 0, label, "sync --offline unexpectedly succeeded")
        self.check(
            "path dependency manifest not found" in proc.stderr,
            label,
            f"stderr was {proc.stderr!r}",
        )
        self.check(not (project / "pafio.lock").exists(), label, "pafio.lock was written on failure")

    def scenario_missing_lockfile(self) -> None:
        label = "negative-missing-lockfile"
        project = self.work_dir / label / "project"
        manifest = write_path_graph_project(project)

        proc = self.run_cli(["sync", "--locked", "--manifest-path", str(manifest)])
        self.check(proc.returncode != 0, label, "sync --locked unexpectedly succeeded")
        self.check("lockfile missing" in proc.stderr, label, f"stderr was {proc.stderr!r}")

    def scenario_tampered_lockfile(self) -> None:
        label = "negative-tampered-lockfile"
        project = self.work_dir / label / "project"
        manifest = write_path_graph_project(project)

        proc = self.run_cli(["sync", "--offline", "--manifest-path", str(manifest)])
        if not self.check(proc.returncode == 0, label, f"setup sync exited {proc.returncode}"):
            return

        lockfile = project / "pafio.lock"
        lock_text = lockfile.read_text(encoding="utf-8")
        lockfile.write_text(lock_text.replace('version = "0.2.0"', 'version = "9.9.9"', 1), encoding="utf-8")

        proc = self.run_cli(["sync", "--locked", "--manifest-path", str(manifest)])
        self.check(proc.returncode != 0, label, "sync --locked unexpectedly succeeded")
        self.check("lockfile is stale" in proc.stderr, label, f"stderr was {proc.stderr!r}")

    def run(self) -> int:
        self.scenario_positive_path_graph()
        self.scenario_missing_path_dependency()
        self.scenario_missing_lockfile()
        self.scenario_tampered_lockfile()
        if self.failures:
            for failure in self.failures:
                print(f"FAIL {failure}")
            return 1
        print("pafio offline black-box integration: 4 scenario(s) passed")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run black-box offline resolution checks against a built pafio binary.")
    parser.add_argument("--pafio-bin", required=True, help="Path to the built pafio executable.")
    parser.add_argument(
        "--work-dir",
        help="Directory for synthetic projects and retained state; defaults to a temporary directory that is removed on exit.",
    )
    args = parser.parse_args()

    pafio_bin = pathlib.Path(args.pafio_bin).resolve()
    if not pafio_bin.is_file():
        print(f"pafio binary not found: {pafio_bin}", file=sys.stderr)
        return 2

    if args.work_dir:
        work_root = pathlib.Path(args.work_dir).resolve()
        work_root.mkdir(parents=True, exist_ok=True)
        run_dir = pathlib.Path(tempfile.mkdtemp(prefix="run-", dir=work_root))
        return Runner(pafio_bin, run_dir).run()

    with tempfile.TemporaryDirectory(prefix="pafio-blackbox-offline-") as tmp:
        return Runner(pafio_bin, pathlib.Path(tmp)).run()


if __name__ == "__main__":
    sys.exit(main())
