#!/usr/bin/env python3
"""
L4 watcher probe — verifies the agent can ingest Apple's update feeds.

Sources tried (in priority order):
  1. ipsw.me v4 API           — clean JSON, community-maintained, ~99% uptime
  2. mesu.apple.com plist     — Apple-canonical, no auth, ~7MB XML
  3. gdmf.apple.com /v2/pmv   — Apple, requires client cert (TODO)

Exit codes:
  0   at least one feed parsed and produced a current build
  1   all feeds failed

Run: python scripts/feed-probe.py
"""
from __future__ import annotations

import json
import plistlib
import sys
import urllib.request
from datetime import datetime, timezone

TIMEOUT = 15
# A handful of representative devices we care about for canary coverage.
DEVICES = ["iPhone15,2", "iPhone16,1", "iPad14,3", "Mac15,3"]


def fetch(url: str, *, binary: bool = False) -> bytes | str:
    req = urllib.request.Request(url, headers={"User-Agent": "tardigrade-probe/0.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        data = r.read()
    return data if binary else data.decode("utf-8")


def probe_ipsw_me() -> dict:
    """Return {device: latest_signed_firmware} from ipsw.me."""
    out = {}
    for dev in DEVICES:
        try:
            payload = json.loads(fetch(f"https://api.ipsw.me/v4/device/{dev}"))
        except Exception as e:
            out[dev] = {"error": f"{type(e).__name__}: {e}"}
            continue
        signed = [f for f in payload.get("firmwares", []) if f.get("signed")]
        if not signed:
            out[dev] = {"error": "no signed firmware listed"}
            continue
        f = signed[0]
        out[dev] = {
            "version": f.get("version"),
            "buildid": f.get("buildid"),
            "released": f.get("releasedate"),
            "url": f.get("url"),
            "size_mb": round(f.get("filesize", 0) / 1024 / 1024, 1) if f.get("filesize") else None,
        }
    return out


def probe_mesu() -> dict:
    """Return summary stats from Apple's MobileAsset feed."""
    raw = fetch(
        "https://mesu.apple.com/assets/com_apple_MobileAsset_SoftwareUpdate/"
        "com_apple_MobileAsset_SoftwareUpdate.xml",
        binary=True,
    )
    plist = plistlib.loads(raw)
    assets = plist.get("Assets", [])
    # Pull the newest OSVersion across all assets as a sanity check.
    versions = sorted({a.get("OSVersion", "") for a in assets if a.get("OSVersion")}, reverse=True)
    return {
        "asset_count": len(assets),
        "feed_size_bytes": len(raw),
        "top_versions": versions[:5],
        "sample_asset_keys": sorted(assets[0].keys())[:15] if assets else [],
    }


def main() -> int:
    report = {
        "probed_at": datetime.now(timezone.utc).isoformat(),
        "sources": {},
    }
    ok = False

    try:
        report["sources"]["ipsw.me"] = probe_ipsw_me()
        if any("version" in v for v in report["sources"]["ipsw.me"].values()):
            ok = True
    except Exception as e:
        report["sources"]["ipsw.me"] = {"error": f"{type(e).__name__}: {e}"}

    try:
        report["sources"]["mesu.apple.com"] = probe_mesu()
        ok = True
    except Exception as e:
        report["sources"]["mesu.apple.com"] = {"error": f"{type(e).__name__}: {e}"}

    print(json.dumps(report, indent=2, default=str))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
