"""tardigrade-watch — CLI entry point for L4 build-id watcher.

Usage:
  tardigrade-watch                       # default devices, default state file
  tardigrade-watch --device iPhone15,2 --device Mac15,3
  tardigrade-watch --state-file /tmp/state.json --no-commit
  tardigrade-watch --json                # machine-readable output only

Exit codes:
  0 — no change
  1 — feed error (degraded)
  2 — unverified new build (manual review)
  3 — verified new build (orchestrator should wake L3)
"""
from __future__ import annotations

import argparse
import json
import sys

from .decision import (
    DECISION_FEED_ERROR,
    DECISION_NEW_BUILD,
    DECISION_NO_CHANGE,
    DECISION_UNVERIFIED,
    commit,
    decide,
    verdict_to_dict,
)
from .feeds import latest_from_ipsw_me, latest_from_mesu
from .state import WatcherState, default_state_path


DEFAULT_DEVICES = ["iPhone15,2", "iPhone16,1", "iPad14,3", "Mac15,3"]
EXIT_BY_OVERALL = {
    DECISION_NO_CHANGE: 0,
    DECISION_FEED_ERROR: 1,
    DECISION_UNVERIFIED: 2,
    DECISION_NEW_BUILD: 3,
}


def format_human(v: dict) -> str:
    lines = [f"observed_at: {v['observed_at']}", f"overall:     {v['overall']}", ""]
    for dv in v["per_device"]:
        marker = {
            DECISION_NO_CHANGE: "  ",
            DECISION_FEED_ERROR: "!!",
            DECISION_UNVERIFIED: "??",
            DECISION_NEW_BUILD: ">>",
        }.get(dv["decision"], "  ")
        prev = dv["previous_buildid"] or "(unseen)"
        cur = dv["current_buildid"] or "(error)"
        lines.append(f"{marker} {dv['device']:<14} {prev} -> {cur}  [{dv['decision']}]")
        if dv["detail"]:
            lines.append(f"     {dv['detail']}")
    if v["feed_errors"]:
        lines += ["", "feed_errors:"] + [f"  - {e}" for e in v["feed_errors"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="L4 build-id watcher for tardigrade.")
    p.add_argument("--device", action="append", help="Device identifier (repeatable). Defaults to a representative set.")
    p.add_argument("--state-file", type=str, default=None, help="Path to watcher state JSON.")
    p.add_argument("--no-commit", action="store_true", help="Don't write state back; useful for dry-runs.")
    p.add_argument("--json", action="store_true", help="Emit JSON only; no human formatting.")
    p.add_argument("--skip-mesu", action="store_true", help="Skip mesu.apple.com cross-reference (faster).")
    args = p.parse_args(argv)

    devices = args.device or DEFAULT_DEVICES
    state_path = args.state_file or str(default_state_path())

    import pathlib
    state = WatcherState.load(pathlib.Path(state_path))

    records = latest_from_ipsw_me(devices)
    mesu_versions: list[str] = []
    if not args.skip_mesu:
        try:
            mesu_versions = latest_from_mesu()
        except Exception as e:
            # Cross-reference is best-effort. Note it but don't fail.
            print(f"warning: mesu fetch failed ({e}); cross-reference disabled", file=sys.stderr)

    verdict = decide(records, state, mesu_versions)

    payload = verdict_to_dict(verdict)
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(format_human(payload))

    if not args.no_commit:
        commit(verdict, state)
        state.save(pathlib.Path(state_path))

    return EXIT_BY_OVERALL.get(verdict.overall, 1)


if __name__ == "__main__":
    sys.exit(main())
