"""Backwards-compat probe entry point.

Earlier iterations shipped scripts/feed-probe.py as a standalone smoke test.
This module exposes the same JSON shape via the installed CLI:

  tardigrade-probe
"""
from __future__ import annotations

import json
import sys

from .feeds import FeedError, FeedRecord, latest_from_ipsw_me, latest_from_mesu


def main(argv: list[str] | None = None) -> int:
    devices = argv or ["iPhone15,2", "iPhone16,1", "iPad14,3", "Mac15,3"]
    records = latest_from_ipsw_me(devices)
    try:
        mesu_versions = latest_from_mesu()
    except Exception as e:
        mesu_versions = []
        mesu_error = f"{type(e).__name__}: {e}"
    else:
        mesu_error = None

    def serialize(r):
        if isinstance(r, FeedRecord):
            return {"version": r.version, "buildid": r.buildid, "released": r.released, "url": r.url}
        if isinstance(r, FeedError):
            return {"error": r.error}
        return None

    report = {
        "sources": {
            "ipsw.me": {dev: serialize(r) for dev, r in records.items()},
            "mesu.apple.com": ({"top_versions": mesu_versions[:5]} if not mesu_error else {"error": mesu_error}),
        }
    }
    print(json.dumps(report, indent=2, default=str))
    return 0 if any(isinstance(r, FeedRecord) for r in records.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or None))
