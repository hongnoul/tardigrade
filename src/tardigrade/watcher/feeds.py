"""Feed clients — talk to Apple update sources, return normalized records.

Each feed function takes a list of device identifiers and returns a dict
keyed by device id. Each value is a `FeedRecord` or a `FeedError`. Network
I/O is injected via a `fetch` callable so tests can mock without monkeypatching.
"""
from __future__ import annotations

import json
import plistlib
import urllib.request
from dataclasses import dataclass
from typing import Callable, Protocol


DEFAULT_TIMEOUT = 15
IPSW_API = "https://api.ipsw.me/v4/device/{device}"
MESU_FEED = (
    "https://mesu.apple.com/assets/com_apple_MobileAsset_SoftwareUpdate/"
    "com_apple_MobileAsset_SoftwareUpdate.xml"
)


class Fetcher(Protocol):
    def __call__(self, url: str, *, timeout: int = DEFAULT_TIMEOUT) -> bytes: ...


def default_fetcher(url: str, *, timeout: int = DEFAULT_TIMEOUT) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "tardigrade/0.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


@dataclass(frozen=True)
class FeedRecord:
    source: str
    device: str
    version: str
    buildid: str
    released: str | None
    url: str | None


@dataclass(frozen=True)
class FeedError:
    source: str
    device: str
    error: str


def latest_from_ipsw_me(devices: list[str], fetch: Fetcher = default_fetcher) -> dict[str, FeedRecord | FeedError]:
    """Fetch the latest *signed* firmware per device from ipsw.me."""
    out: dict[str, FeedRecord | FeedError] = {}
    for dev in devices:
        try:
            raw = fetch(IPSW_API.format(device=dev))
            payload = json.loads(raw)
        except Exception as e:
            out[dev] = FeedError("ipsw.me", dev, f"{type(e).__name__}: {e}")
            continue
        signed = [f for f in payload.get("firmwares", []) if f.get("signed")]
        if not signed:
            out[dev] = FeedError("ipsw.me", dev, "no signed firmware listed")
            continue
        f = signed[0]
        out[dev] = FeedRecord(
            source="ipsw.me",
            device=dev,
            version=f.get("version", ""),
            buildid=f.get("buildid", ""),
            released=f.get("releasedate"),
            url=f.get("url"),
        )
    return out


def latest_from_mesu(fetch: Fetcher = default_fetcher) -> list[str]:
    """Pull top OSVersions from Apple's MobileAsset feed. Used as cross-reference.

    The mesu feed mixes real and synthetic version strings; callers should
    treat the output as a *set membership* check, not a primary signal.
    """
    raw = fetch(MESU_FEED, timeout=30)
    plist = plistlib.loads(raw)
    versions = {a.get("OSVersion", "") for a in plist.get("Assets", []) if a.get("OSVersion")}
    return sorted(versions, reverse=True)


_MESU_OTA_PREFIX = "9.9."  # Apple's OTA delta-package synthetic version namespace


def _normalize_mesu_version(mv: str) -> str:
    """Strip Apple's OTA delta prefix so `9.9.26.5` compares as `26.5`."""
    return mv[len(_MESU_OTA_PREFIX):] if mv.startswith(_MESU_OTA_PREFIX) else mv


def cross_reference(record: FeedRecord, mesu_versions: list[str]) -> bool:
    """Return True if the ipsw.me record's version appears in the mesu feed.

    mesu publishes OTA delta packages under a synthetic `9.9.<version>` namespace,
    so we normalize before comparing. We accept exact, prefix, or suffix matches
    to absorb the common case where one source has a point-release suffix the
    other doesn't (e.g. `26.5` vs `26.5.1`).
    """
    v = record.version
    if not v:
        return False
    for mv in mesu_versions:
        normalized = _normalize_mesu_version(mv)
        if normalized == v or normalized.startswith(v + ".") or v.startswith(normalized + "."):
            return True
    return False
