from dataclasses import FrozenInstanceError
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from pafio_config import ConfigStore


class SnapshotTests(unittest.TestCase):
    def test_reload_and_retain_last_good(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            with patch.dict("os.environ", PAFIO_CONFIG=str(path)):
                store = ConfigStore()
                old = store.snapshot()
                path.write_text("[registry]\nmetadata_max_bytes=42")
                updated = store.snapshot()
                self.assertEqual(updated.metadata_max_bytes, 42)
                self.assertNotEqual(old.metadata_max_bytes, 42)
                with self.assertRaises(FrozenInstanceError):
                    updated.metadata_max_bytes = 1
                path.write_text("broken")
                with self.assertWarns(RuntimeWarning):
                    self.assertIs(updated, store.snapshot())
                path.unlink()
                self.assertEqual(old, store.snapshot())
