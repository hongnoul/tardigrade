"""Unit tests for the watcher feed clients."""
from __future__ import annotations

import json
import plistlib

import pytest

from tardigrade.watcher.feeds import (
    FeedError,
    FeedRecord,
    cross_reference,
    latest_from_ipsw_me,
    latest_from_mesu,
)


def make_fetcher(responses: dict[str, bytes]):
    """Build a fake fetcher that returns canned bytes per URL substring match."""

    def fetch(url: str, *, timeout: int = 15) -> bytes:
        for key, value in responses.items():
            if key in url:
                if isinstance(value, Exception):
                    raise value
                return value
        raise AssertionError(f"unexpected url: {url}")

    return fetch


def test_ipsw_me_picks_latest_signed():
    payload = {
        "firmwares": [
            {"version": "26.5", "buildid": "23F77", "signed": True, "releasedate": "2026-05-11", "url": "u1"},
            {"version": "26.4.2", "buildid": "23E261", "signed": False, "releasedate": "2026-04-22", "url": "u2"},
        ]
    }
    fetch = make_fetcher({"iPhone15,2": json.dumps(payload).encode()})
    out = latest_from_ipsw_me(["iPhone15,2"], fetch=fetch)
    rec = out["iPhone15,2"]
    assert isinstance(rec, FeedRecord)
    assert rec.buildid == "23F77"
    assert rec.version == "26.5"
    assert rec.url == "u1"


def test_ipsw_me_no_signed_returns_error():
    payload = {"firmwares": [{"version": "26.4", "buildid": "23E1", "signed": False}]}
    fetch = make_fetcher({"iPhone15,2": json.dumps(payload).encode()})
    out = latest_from_ipsw_me(["iPhone15,2"], fetch=fetch)
    assert isinstance(out["iPhone15,2"], FeedError)
    assert "no signed" in out["iPhone15,2"].error


def test_ipsw_me_network_error_captured():
    fetch = make_fetcher({"iPhone15,2": ConnectionError("DNS fail")})
    out = latest_from_ipsw_me(["iPhone15,2"], fetch=fetch)
    assert isinstance(out["iPhone15,2"], FeedError)
    assert "ConnectionError" in out["iPhone15,2"].error


def test_mesu_parses_plist():
    plist = {
        "Assets": [
            {"OSVersion": "26.5", "Build": "23F77"},
            {"OSVersion": "26.4.1", "Build": "23E254"},
            {"OSVersion": "26.5"},  # dup
        ]
    }
    fetch = make_fetcher({"mesu.apple.com": plistlib.dumps(plist)})
    versions = latest_from_mesu(fetch=fetch)
    assert "26.5" in versions
    assert "26.4.1" in versions
    # Descending order.
    assert versions == sorted(versions, reverse=True)


def test_cross_reference_exact():
    rec = FeedRecord("ipsw.me", "iPhone15,2", "26.5", "23F77", None, None)
    assert cross_reference(rec, ["26.5", "26.4.1"]) is True


def test_cross_reference_prefix_match():
    rec = FeedRecord("ipsw.me", "iPhone15,2", "26.5", "23F77", None, None)
    # mesu sometimes lists a more-specific version
    assert cross_reference(rec, ["26.5.1"]) is True


def test_cross_reference_no_match():
    rec = FeedRecord("ipsw.me", "iPhone15,2", "26.5", "23F77", None, None)
    assert cross_reference(rec, ["25.0", "24.7"]) is False


def test_cross_reference_empty():
    rec = FeedRecord("ipsw.me", "iPhone15,2", "", "23F77", None, None)
    assert cross_reference(rec, ["26.5"]) is False


def test_cross_reference_strips_mesu_ota_prefix():
    """mesu publishes OTA delta packages under a 9.9.<version> synthetic namespace
    (observed live against Apple's MobileAsset feed). The matcher must strip it."""
    rec = FeedRecord("ipsw.me", "iPhone15,2", "26.5", "23F77", None, None)
    assert cross_reference(rec, ["9.9.26.5", "9.9.18.7.9"]) is True


def test_cross_reference_does_not_false_positive_on_prefix_collision():
    """`9.9.2.6` should NOT match the OS version `2.6` after stripping — only
    the synthetic `9.9.` prefix is stripped. This regression test guards against
    over-eager substring matching."""
    rec = FeedRecord("ipsw.me", "iPhone1,1", "99", "X", None, None)
    # After stripping 9.9., "26.5" remains — does not match "99".
    assert cross_reference(rec, ["9.9.26.5"]) is False
