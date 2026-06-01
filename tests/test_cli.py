"""CLI smoke tests — invoke the entry point in a subprocess and check exit codes.

These are pure-Python integration tests; they monkey the network layer via
imports so no real HTTP happens.
"""
from __future__ import annotations

import json
import sys
from unittest.mock import patch

import pytest

from tardigrade.watcher import cli
from tardigrade.watcher.feeds import FeedRecord


@pytest.fixture
def fake_feeds(monkeypatch):
    """Replace network calls with deterministic in-memory data."""

    def fake_ipsw(devices, fetch=None):
        return {
            "iPhone15,2": FeedRecord("ipsw.me", "iPhone15,2", "26.5", "23F77", "2026-05-11", "https://u/1"),
            "Mac15,3": FeedRecord("ipsw.me", "Mac15,3", "26.5", "25F71", "2026-05-11", "https://u/2"),
        }

    def fake_mesu(fetch=None):
        return ["26.5", "26.4.1"]

    monkeypatch.setattr(cli, "latest_from_ipsw_me", fake_ipsw)
    monkeypatch.setattr(cli, "latest_from_mesu", fake_mesu)


def test_cli_fresh_state_emits_new_build_exit_code(tmp_path, fake_feeds, capsys):
    state_file = tmp_path / "state.json"
    rc = cli.main(["--state-file", str(state_file), "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 3  # new_build
    assert out["overall"] == "new_build"
    # State should now be populated.
    assert state_file.exists()


def test_cli_second_run_no_change(tmp_path, fake_feeds, capsys):
    state_file = tmp_path / "state.json"
    # Prime state.
    cli.main(["--state-file", str(state_file), "--json"])
    capsys.readouterr()
    # Re-run with identical feed → no change.
    rc = cli.main(["--state-file", str(state_file), "--json"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["overall"] == "no_change"


def test_cli_no_commit_does_not_persist(tmp_path, fake_feeds, capsys):
    state_file = tmp_path / "state.json"
    rc = cli.main(["--state-file", str(state_file), "--no-commit", "--json"])
    assert rc == 3
    assert not state_file.exists()


def test_cli_human_output_is_readable(tmp_path, fake_feeds, capsys):
    state_file = tmp_path / "state.json"
    rc = cli.main(["--state-file", str(state_file), "--device", "iPhone15,2"])
    out = capsys.readouterr().out
    assert "iPhone15,2" in out
    assert "new_build" in out
    assert rc == 3
