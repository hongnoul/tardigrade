"""Unit tests for watcher state persistence."""
from __future__ import annotations

import json

import pytest

from tardigrade.watcher.state import WatcherState


def test_load_missing_returns_empty(tmp_path):
    state = WatcherState.load(tmp_path / "nonexistent.json")
    assert state.by_device == {}


def test_load_malformed_returns_empty(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not valid json")
    state = WatcherState.load(p)
    assert state.by_device == {}


def test_record_and_save_round_trip(tmp_path):
    p = tmp_path / "state.json"
    state = WatcherState.empty()
    state.record("iPhone15,2", buildid="23F77", version="26.5", observed_at="2026-06-01T00:00:00Z", url="u1")
    state.save(p)

    reloaded = WatcherState.load(p)
    assert reloaded.previous_buildid("iPhone15,2") == "23F77"
    assert reloaded.by_device["iPhone15,2"]["version"] == "26.5"
    assert reloaded.by_device["iPhone15,2"]["url"] == "u1"


def test_previous_buildid_unseen_device(tmp_path):
    state = WatcherState.empty()
    assert state.previous_buildid("iPhone99,1") is None


def test_save_is_atomic_no_partial_file(tmp_path):
    """Atomic write must not leave a partial file if write succeeds, and must
    leave the old contents intact across a crash (we can't easily simulate the
    crash, but we can check the temp-file pattern doesn't pollute the dir)."""
    p = tmp_path / "state.json"
    state = WatcherState.empty()
    state.record("iPad14,3", buildid="23F77", version="26.5", observed_at="x", url=None)
    state.save(p)

    # No leftover temp files starting with our prefix.
    leftovers = [f for f in tmp_path.iterdir() if f.name.startswith(".watcher.")]
    assert leftovers == []
    # File is valid JSON.
    json.loads(p.read_text())


def test_load_preserves_existing_devices(tmp_path):
    p = tmp_path / "state.json"
    p.write_text(json.dumps({"by_device": {"iPhone15,2": {"buildid": "23F77", "version": "26.5", "observed_at": "t", "url": None}}}))
    state = WatcherState.load(p)
    assert state.previous_buildid("iPhone15,2") == "23F77"
