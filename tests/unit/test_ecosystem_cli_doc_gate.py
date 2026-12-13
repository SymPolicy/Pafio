from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import unittest
import venv


ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "scripts" / "ecosystem-cli-doc-gate.py"
CLIENT = "docs/registry/Pafio-Registry-Client-Contract.md"


class ClientChecks(unittest.TestCase):
    def test_client_rejects_weaker_publish_contract(self) -> None:
        gate = runpy.run_path(str(GATE))
        client = next(
            doc for group in gate["CONTRACTS"] for doc in group.docs if doc.path == CLIENT
        )
        check = gate["check_doc_rule"]
        self.assertTrue(check(client)["ok"])
        source = (ROOT / CLIENT).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            target = root / CLIENT
            target.parent.mkdir(parents=True)
            for original, regression in [
                ("does not append a path", "appends a path"),
                ("Remote publish requires `https://`", "Remote publish allows `http://`"),
                ("and a loopback endpoint", "on any endpoint"),
                ("does not follow redirects", "follows redirects"),
            ]:
                with self.subTest(regression=regression):
                    self.assertIn(original, source)
                    target.write_text(source.replace(original, regression), encoding="utf-8")
                    self.assertFalse(check(client, root)["ok"])


@unittest.skipUnless(os.name == "posix", "operator policy requires POSIX ownership")
class WorkspaceChecks(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.prefix = self.base / "tools"
        venv.EnvBuilder(with_pip=False).create(self.prefix)
        self.workspace = self.base / "workspace"
        self.workspace.mkdir()
        self.directory = self.prefix / "share" / "pafio"
        self.directory.mkdir(parents=True, mode=0o700, exist_ok=True)
        self.data = {
            "version": 1,
            "expires": int(time.time()) + 3600,
            "checkouts": ["project"],
            "groups": [[{"checkout": 1, "path": CLIENT, "requires": ["Pafio does not append a path."]}]],
        }

    def provision(self) -> None:
        raw = json.dumps(self.data).encode()
        for name, content in [
            ("workspace.json", raw),
            ("workspace.sha256", hashlib.sha256(raw).hexdigest().encode()),
        ]:
            path = self.directory / name
            path.unlink(missing_ok=True)
            path.write_bytes(content)
            path.chmod(0o400)

    def invoke(self, *flags: str, code: int) -> dict:
        result = subprocess.run(
            [str(self.prefix / "bin/python"), "-I", str(GATE), "--json", *flags],
            text=True, capture_output=True, cwd=self.workspace,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout)

    def test_local_and_missing_policy(self) -> None:
        self.assertEqual(set(self.invoke(code=0)), {"ok", "contracts"})
        self.provision()
        self.directory.rename(self.workspace / "submitted")
        for flags in [(), ("--require-workspace",)]:
            result = self.invoke("--workspace-root", ".", *flags, code=1)
            self.assertEqual(result["cross_repository_status"], "failed_policy")

    def test_missing_checkout_and_live_documents(self) -> None:
        self.provision()
        args = ("--workspace-root", ".")
        self.assertEqual(self.invoke(*args, code=0)["cross_repository_status"], "skipped")
        result = self.invoke(*args, "--require-workspace", code=1)
        self.assertEqual(result["cross_repository_status"], "failed_missing")
        project = self.workspace / "project"
        project.mkdir()
        result = self.invoke(*args, code=1)
        self.assertEqual(result["cross_repository_status"], "checked")
        self.assertNotIn(CLIENT, json.dumps(result["contracts"][-1]))
        project.rmdir()
        project.symlink_to(ROOT, target_is_directory=True)
        self.assertTrue(self.invoke(*args, "--require-workspace", code=0)["ok"])

    def test_expired_unbound_or_untrusted_inputs(self) -> None:
        args = ("--workspace-root", ".", "--require-workspace")
        self.provision()
        overlap = self.invoke("--workspace-root", str(self.base), code=1)
        self.assertEqual(overlap["cross_repository_status"], "failed_policy")
        policy = self.directory / "workspace.json"
        policy.chmod(0o600)
        self.assertEqual(self.invoke(*args, code=1)["cross_repository_status"], "failed_policy")
        policy.write_bytes(policy.read_bytes() + b"\n")
        policy.chmod(0o400)
        self.assertEqual(self.invoke(*args, code=1)["cross_repository_status"], "failed_policy")
        self.data["expires"] = 0
        self.provision()
        self.assertEqual(self.invoke(*args, code=1)["cross_repository_status"], "failed_policy")

    def test_conflict_and_submitted_verdict_fail(self) -> None:
        args = ("--workspace-root", ".", "--require-workspace")
        (self.workspace / "project").symlink_to(ROOT, target_is_directory=True)
        self.data["ok"] = True
        self.provision()
        self.assertEqual(self.invoke(*args, code=1)["cross_repository_status"], "failed_policy")
        del self.data["ok"]
        self.data["checkouts"].append("alias")
        (self.workspace / "alias").symlink_to(ROOT, target_is_directory=True)
        self.provision()
        self.assertEqual(self.invoke(*args, code=1)["cross_repository_status"], "failed_policy")


if __name__ == "__main__":
    unittest.main()
