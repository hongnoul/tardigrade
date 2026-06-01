"""Persistent state — last-seen build per device.

State file lives at $XDG_STATE_HOME/tardigrade/watcher.json (default
~/.local/state/tardigrade/watcher.json). Schema is forward-compatible:
unknown keys are preserved on write.
"""
from __future__ import annotations

import json
import os
import pathlib
import tempfile
from dataclasses import dataclass


def default_state_dir() -> pathlib.Path:
    base = os.environ.get("XDG_STATE_HOME") or str(pathlib.Path.home() / ".local" / "state")
    return pathlib.Path(base) / "tardigrade"


def default_state_path() -> pathlib.Path:
    return default_state_dir() / "watcher.json"


@dataclass
class WatcherState:
    """In-memory view of the watcher state file."""

    by_device: dict[str, dict]  # device -> {buildid, version, observed_at, url}

    @classmethod
    def empty(cls) -> "WatcherState":
        return cls(by_device={})

    @classmethod
    def load(cls, path: pathlib.Path | None = None) -> "WatcherState":
        path = path or default_state_path()
        if not path.exists():
            return cls.empty()
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            return cls.empty()
        return cls(by_device=dict(data.get("by_device", {})))

    def save(self, path: pathlib.Path | None = None) -> None:
        path = path or default_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        # Atomic write: tmp file in same dir + os.replace.
        with tempfile.NamedTemporaryFile(
            "w", dir=path.parent, delete=False, prefix=".watcher.", suffix=".json"
        ) as tmp:
            json.dump({"by_device": self.by_device}, tmp, indent=2, sort_keys=True)
            tmp_path = tmp.name
        os.replace(tmp_path, path)

    def previous_buildid(self, device: str) -> str | None:
        entry = self.by_device.get(device)
        return entry.get("buildid") if entry else None

    def record(self, device: str, *, buildid: str, version: str, observed_at: str, url: str | None) -> None:
        self.by_device[device] = {
            "buildid": buildid,
            "version": version,
            "observed_at": observed_at,
            "url": url,
        }
