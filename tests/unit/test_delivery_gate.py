from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "delivery-gate.py"
SPEC = importlib.util.spec_from_file_location("delivery_gate", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
delivery_gate = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = delivery_gate
SPEC.loader.exec_module(delivery_gate)


class DeliveryGateTests(unittest.TestCase):
    def _create_required_layout(self, export_root: pathlib.Path) -> None:
        for relative in delivery_gate.REQUIRED_PATHS:
            (export_root / relative).mkdir(parents=True, exist_ok=True)
        (export_root / ".gitignore").write_text("build/\n", encoding="utf-8")

    def test_validate_export_tree_requires_core_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            export_root = pathlib.Path(tmp_dir)
            errors = delivery_gate.validate_export_tree(export_root)
        self.assertTrue(any("missing required delivery path" in error for error in errors))

    def test_validate_export_tree_rejects_forbidden_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            export_root = pathlib.Path(tmp_dir)
            self._create_required_layout(export_root)
            (export_root / "build" / "cache.txt").parent.mkdir(parents=True, exist_ok=True)
            (export_root / "build" / "cache.txt").write_text("x", encoding="utf-8")
            (export_root / "foo.log").write_text("x", encoding="utf-8")

            errors = delivery_gate.validate_export_tree(export_root)

        self.assertTrue(any("forbidden delivery path" in error for error in errors))
        self.assertTrue(any("foo.log" in error for error in errors))

    def _init_source_repo(self, source: pathlib.Path, tracked: list[str]) -> None:
        subprocess.run(["git", "init", "-q"], cwd=source, check=True, capture_output=True)
        for relative in tracked:
            subprocess.run(
                ["git", "add", relative], cwd=source, check=True, capture_output=True
            )

    def test_copy_exports_only_tracked_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = pathlib.Path(tmp_dir) / "source"
            export = pathlib.Path(tmp_dir) / "export"
            self._create_required_layout(source)
            shutil.copy2(
                ROOT / "scripts/copy-to-external-repo.sh",
                source / "scripts/copy-to-external-repo.sh",
            )
            untracked = (
                "build-convergence/CMakeFiles/CompilerIdC/tmp/cache.txt",
                "build-release-alpha/_deps/library-build/generated.txt",
                ".env",
                "scratch/credentials.json",
            )
            tracked = (
                "docs/examples/build-guide/source.md",
                "tests/fixtures/build-task/input.txt",
                "src/source.cpp",
                "contracts/api.json",
                ".github/workflows/ci.yml",
                "scripts/copy-to-external-repo.sh",
            )
            for relative in (*untracked, *tracked):
                if relative == "scripts/copy-to-external-repo.sh":
                    continue
                path = source / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(relative, encoding="utf-8")
            self._init_source_repo(source, list(tracked))

            subprocess.run(
                ["bash", str(source / "scripts/copy-to-external-repo.sh"), str(export)],
                check=True, capture_output=True, text=True,
            )

            self.assertEqual(delivery_gate.validate_export_tree(export), [])
            self.assertEqual(list(export.glob("build-*")), [])
            for relative in untracked:
                self.assertEqual((source / relative).read_text(), relative)
                self.assertFalse((export / relative).exists())
            for relative in tracked:
                self.assertEqual((export / relative).read_text(), (source / relative).read_text())

    def test_copy_rejects_tracked_credential_containers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = pathlib.Path(tmp_dir) / "source"
            export = pathlib.Path(tmp_dir) / "export"
            self._create_required_layout(source)
            shutil.copy2(
                ROOT / "scripts/copy-to-external-repo.sh",
                source / "scripts/copy-to-external-repo.sh",
            )
            (source / "config/.env").parent.mkdir(parents=True, exist_ok=True)
            (source / "config/.env").write_text("TOKEN=x\n", encoding="utf-8")
            self._init_source_repo(source, ["config/.env", "scripts/copy-to-external-repo.sh"])

            proc = subprocess.run(
                ["bash", str(source / "scripts/copy-to-external-repo.sh"), str(export)],
                capture_output=True, text=True,
            )

            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("credential container", proc.stderr)
            self.assertFalse((export / "config/.env").exists())

    def test_copy_preserves_destination_git_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = pathlib.Path(tmp_dir) / "source"
            export = pathlib.Path(tmp_dir) / "export"
            self._create_required_layout(source)
            shutil.copy2(
                ROOT / "scripts/copy-to-external-repo.sh",
                source / "scripts/copy-to-external-repo.sh",
            )
            tracked = ("docs/guide.md", "src/source.cpp", "scripts/copy-to-external-repo.sh")
            for relative in tracked:
                if relative == "scripts/copy-to-external-repo.sh":
                    continue
                path = source / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(relative, encoding="utf-8")
            self._init_source_repo(source, list(tracked))
            export.mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=export, check=True, capture_output=True)
            (export / ".git" / "sentinel").write_text("keep", encoding="utf-8")
            (export / "stale.txt").write_text("remove", encoding="utf-8")

            subprocess.run(
                ["bash", str(source / "scripts/copy-to-external-repo.sh"), str(export)],
                check=True, capture_output=True, text=True,
            )

            self.assertTrue((export / ".git").is_dir())
            self.assertEqual((export / ".git" / "sentinel").read_text(), "keep")
            self.assertFalse((export / "stale.txt").exists())
            for relative in tracked:
                self.assertEqual((export / relative).read_text(), (source / relative).read_text())

    def test_copy_preserves_destination_git_metadata_under_glob_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = pathlib.Path(tmp_dir) / "source"
            export = pathlib.Path(tmp_dir) / "target[backup]"
            self._create_required_layout(source)
            shutil.copy2(
                ROOT / "scripts/copy-to-external-repo.sh",
                source / "scripts/copy-to-external-repo.sh",
            )
            tracked = ("docs/guide.md", "src/source.cpp", "scripts/copy-to-external-repo.sh")
            for relative in tracked:
                if relative == "scripts/copy-to-external-repo.sh":
                    continue
                path = source / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(relative, encoding="utf-8")
            self._init_source_repo(source, list(tracked))
            export.mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=export, check=True, capture_output=True)
            (export / ".git" / "sentinel").write_text("keep", encoding="utf-8")
            (export / "stale.txt").write_text("remove", encoding="utf-8")

            subprocess.run(
                ["bash", str(source / "scripts/copy-to-external-repo.sh"), str(export)],
                check=True, capture_output=True, text=True,
            )

            self.assertTrue((export / ".git").is_dir())
            self.assertEqual((export / ".git" / "sentinel").read_text(), "keep")
            self.assertFalse((export / "stale.txt").exists())
            for relative in tracked:
                self.assertEqual((export / relative).read_text(), (source / relative).read_text())

    def test_copy_rejects_filesystem_root_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = pathlib.Path(tmp_dir) / "source"
            stubs = pathlib.Path(tmp_dir) / "stubs"
            calls = pathlib.Path(tmp_dir) / "calls.log"
            self._create_required_layout(source)
            shutil.copy2(
                ROOT / "scripts/copy-to-external-repo.sh",
                source / "scripts/copy-to-external-repo.sh",
            )
            self._init_source_repo(source, ["scripts/copy-to-external-repo.sh"])
            stubs.mkdir()
            for tool in ("find", "rsync"):
                stub = stubs / tool
                stub.write_text(
                    f'#!/usr/bin/env bash\necho "{tool}" >> "{calls}"\n',
                    encoding="utf-8",
                )
                stub.chmod(0o755)
            env = dict(os.environ)
            env["PATH"] = f"{stubs}:{env.get('PATH', '')}"

            proc = subprocess.run(
                ["bash", str(source / "scripts/copy-to-external-repo.sh"), "/"],
                capture_output=True, text=True, env=env,
            )

            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("filesystem root", proc.stderr)
            self.assertFalse(calls.exists())

    def test_copy_rejects_ancestor_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = pathlib.Path(tmp_dir) / "ancestor" / "source"
            self._create_required_layout(source)
            shutil.copy2(
                ROOT / "scripts/copy-to-external-repo.sh",
                source / "scripts/copy-to-external-repo.sh",
            )
            self._init_source_repo(source, ["scripts/copy-to-external-repo.sh"])
            marker = source / "src" / "keep.txt"
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("source content", encoding="utf-8")

            proc = subprocess.run(
                ["bash", str(source / "scripts/copy-to-external-repo.sh"), str(source.parent)],
                capture_output=True, text=True,
            )

            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("ancestor", proc.stderr)
            self.assertEqual(marker.read_text(), "source content")

    def test_main_fails_when_step_fails(self) -> None:
        fake_copy_result = mock.Mock(returncode=0, stdout="", stderr="")
        pass_step = {"name": "delivery_no_binaries", "ok": True, "stdout": "", "stderr": ""}
        fail_step = {"name": "delivery_native_check", "ok": False, "stdout": "", "stderr": "boom", "returncode": 1}
        with mock.patch.object(delivery_gate, "validate_export_tree", return_value=[]):
            with mock.patch.object(delivery_gate, "delivery_steps", return_value=[mock.Mock(name="s1"), mock.Mock(name="s2")]):
                with mock.patch.object(delivery_gate, "run_step", side_effect=[pass_step, fail_step]):
                    with mock.patch.object(delivery_gate.subprocess, "run", return_value=fake_copy_result):
                        with contextlib.redirect_stderr(io.StringIO()):
                            rc = delivery_gate.main(["--json"])
        self.assertEqual(rc, 1)
