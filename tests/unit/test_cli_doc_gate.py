from __future__ import annotations

from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "scripts" / "cli-doc-gate.py"
CLIENT = "docs/registry/Pafio-Registry-Client-Contract.md"


class ClientChecks(unittest.TestCase):
    def test_client_rejects_weaker_publish_contract(self) -> None:
        gate = runpy.run_path(str(GATE))
        client = next(
            doc for group in gate["LOCAL_CONTRACTS"] for doc in group.docs if doc.path == CLIENT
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


if __name__ == "__main__":
    unittest.main()
