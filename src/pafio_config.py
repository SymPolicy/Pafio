"""Pafio runtime configuration. Capture one immutable snapshot per operation."""
import os
import stat
import threading
import tomllib
import warnings
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RuntimeConfig:
    max_stdout_bytes: int
    max_stderr_bytes: int
    connect_timeout_seconds: int
    metadata_max_bytes: int
    artifact_max_bytes: int


_SCHEMA = tomllib.loads((Path(__file__).resolve().parents[1] / "config.example.toml").read_text("utf-8"))
_DEFAULTS = RuntimeConfig(**{k: v for section in _SCHEMA.values() for k, v in section.items()})


def parse_runtime_config(data: bytes) -> RuntimeConfig:
    values = dict(vars(_DEFAULTS))
    for section, table in tomllib.loads(data.decode("utf-8")).items():
        if section not in _SCHEMA or not isinstance(table, dict):
            raise ValueError("unknown or invalid configuration section")
        for key, value in table.items():
            if key not in _SCHEMA[section] or type(value) is not int or not 1 <= value <= 0xffffffff:
                raise ValueError("unknown key or invalid integer")
            values[key] = value
    return RuntimeConfig(**values)


class ConfigStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._source = None
        self._checked = None
        self._snapshot = _DEFAULTS

    def snapshot(self):
        override = os.environ.get("PAFIO_CONFIG")
        home = os.environ.get("PAFIO_HOME")
        if override:
            path = Path(override).absolute()
        elif home:
            path = Path(home) / "config.toml"
        else:
            user_home = os.environ.get("HOME")
            path = (Path(user_home) if user_home else Path.home()) / ".pafio" / "config.toml"
        with self._lock:
            if path != self._source:
                self._source, self._checked, self._snapshot = path, None, _DEFAULTS
            try:
                if not stat.S_ISREG(path.stat().st_mode):
                    raise ValueError("not a regular file")
                with path.open("rb") as stream:
                    data = stream.read(65537)
                if len(data) > 65536:
                    raise ValueError("configuration too large")
                if data != self._checked:
                    self._checked = data
                    self._snapshot = parse_runtime_config(data)
            except FileNotFoundError:
                self._checked, self._snapshot = None, _DEFAULTS
            except (ValueError, OSError):
                warnings.warn("rejected Pafio runtime configuration; retaining the last valid snapshot", RuntimeWarning)
            return self._snapshot


runtime_config_snapshot = ConfigStore().snapshot
