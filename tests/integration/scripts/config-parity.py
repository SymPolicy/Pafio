import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from pafio_config import ConfigStore, parse_runtime_config


def main(native):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "config.toml"
        for case in (b"", b"[network]\nconnect_timeout_seconds = 1", b"[process]\nmax_stdout_bytes=2\nmax_stderr_bytes=3\n[registry]\nmetadata_max_bytes=4\nartifact_max_bytes=5", b"[invalid]", b"[process]\nmax_stdout_bytes=true", b"[network]\nconnect_timeout_seconds=0", b"[registry]\nartifact_max_bytes=4294967296", b"broken"):
            path.write_bytes(case)
            run = subprocess.run([native], env={**os.environ, "PAFIO_CONFIG": str(path)}, capture_output=True, check=True)
            try:
                result = parse_runtime_config(case)
                assert not run.stderr
            except ValueError:
                result = parse_runtime_config(b"")
                assert b"rejected" in run.stderr
            assert json.loads(run.stdout) == vars(result)

        home = Path(tmp) / "profile-\u96ea\U0001f331"
        config = home / ".pafio" / "config.toml"
        config.parent.mkdir(parents=True)
        config.write_text("[process]\nmax_stdout_bytes = 123", encoding="utf-8")
        env = {key: value for key, value in os.environ.items() if key.upper() not in {
            "PAFIO_CONFIG", "PAFIO_HOME", "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH",
        }}
        env["USERPROFILE" if os.name == "nt" else "HOME"] = str(home)
        run = subprocess.run([native], env=env, capture_output=True, check=True)
        with patch.dict(os.environ, env, clear=True):
            result = ConfigStore().snapshot()
        assert result.max_stdout_bytes == 123
        assert not run.stderr
        assert json.loads(run.stdout) == vars(result)


if __name__ == "__main__":
    main(sys.argv[1])
