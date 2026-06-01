"""Decision logic — turn fresh feed records + persisted state into verdicts.

Pure functions, no I/O. Tested independently from the network layer.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from .feeds import FeedError, FeedRecord, cross_reference
from .state import WatcherState


# Decision values. These are stable strings — the orchestrator FSM matches on them.
DECISION_NO_CHANGE = "no_change"
DECISION_NEW_BUILD = "new_build"            # primary signal: a device moved to a new buildid
DECISION_UNVERIFIED = "unverified"          # new build but cross-reference failed; manual review
DECISION_FEED_ERROR = "feed_error"          # couldn't read any feed; degraded


@dataclass
class DeviceVerdict:
    device: str
    decision: str
    previous_buildid: str | None
    current_buildid: str | None
    version: str | None
    url: str | None
    cross_referenced: bool
    detail: str = ""


@dataclass
class WatchVerdict:
    """Top-level verdict the orchestrator consumes."""

    observed_at: str
    overall: str  # worst-case decision across all devices, by severity
    per_device: list[DeviceVerdict] = field(default_factory=list)
    feed_errors: list[str] = field(default_factory=list)


# Severity ordering for `overall` rollup. Higher = more attention required.
_SEVERITY = {
    DECISION_NO_CHANGE: 0,
    DECISION_FEED_ERROR: 1,
    DECISION_UNVERIFIED: 2,
    DECISION_NEW_BUILD: 3,
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def decide(
    records: dict[str, FeedRecord | FeedError],
    state: WatcherState,
    mesu_versions: list[str] | None,
    *,
    now: str | None = None,
) -> WatchVerdict:
    """Compare fresh feed records against persisted state. No side effects on `state`.

    The caller is responsible for committing observed records back to state after
    acting on the verdict (this keeps the function deterministic and testable).
    """
    now = now or _now_iso()
    verdicts: list[DeviceVerdict] = []
    feed_errors: list[str] = []

    for device, record in records.items():
        if isinstance(record, FeedError):
            feed_errors.append(f"{record.source}:{device}: {record.error}")
            verdicts.append(
                DeviceVerdict(
                    device=device,
                    decision=DECISION_FEED_ERROR,
                    previous_buildid=state.previous_buildid(device),
                    current_buildid=None,
                    version=None,
                    url=None,
                    cross_referenced=False,
                    detail=record.error,
                )
            )
            continue

        prev = state.previous_buildid(device)
        if prev == record.buildid:
            verdicts.append(
                DeviceVerdict(
                    device=device,
                    decision=DECISION_NO_CHANGE,
                    previous_buildid=prev,
                    current_buildid=record.buildid,
                    version=record.version,
                    url=record.url,
                    cross_referenced=True,  # we trust persisted prev; no need to recheck
                )
            )
            continue

        cross_ref_ok = cross_reference(record, mesu_versions or [])
        decision = DECISION_NEW_BUILD if cross_ref_ok else DECISION_UNVERIFIED
        detail = "" if cross_ref_ok else "mesu cross-reference failed; not in MobileAsset feed"
        verdicts.append(
            DeviceVerdict(
                device=device,
                decision=decision,
                previous_buildid=prev,
                current_buildid=record.buildid,
                version=record.version,
                url=record.url,
                cross_referenced=cross_ref_ok,
                detail=detail,
            )
        )

    overall = max((v.decision for v in verdicts), key=lambda d: _SEVERITY.get(d, 0), default=DECISION_NO_CHANGE)

    return WatchVerdict(
        observed_at=now,
        overall=overall,
        per_device=verdicts,
        feed_errors=feed_errors,
    )


def commit(verdict: WatchVerdict, state: WatcherState) -> None:
    """Persist observed buildids for devices where the read succeeded.

    Called by the CLI *after* the verdict has been emitted, so a fresh
    new-build signal isn't swallowed by recording it before notification.
    """
    for dv in verdict.per_device:
        if dv.decision == DECISION_FEED_ERROR or dv.current_buildid is None:
            continue
        state.record(
            dv.device,
            buildid=dv.current_buildid,
            version=dv.version or "",
            observed_at=verdict.observed_at,
            url=dv.url,
        )


def verdict_to_dict(v: WatchVerdict) -> dict:
    return {
        "observed_at": v.observed_at,
        "overall": v.overall,
        "feed_errors": v.feed_errors,
        "per_device": [asdict(dv) for dv in v.per_device],
    }
