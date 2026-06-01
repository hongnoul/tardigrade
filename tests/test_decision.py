"""Unit tests for the decision logic — the heart of L4."""
from __future__ import annotations

from tardigrade.watcher.decision import (
    DECISION_FEED_ERROR,
    DECISION_NEW_BUILD,
    DECISION_NO_CHANGE,
    DECISION_UNVERIFIED,
    commit,
    decide,
)
from tardigrade.watcher.feeds import FeedError, FeedRecord
from tardigrade.watcher.state import WatcherState


def make_record(device="iPhone15,2", buildid="23F77", version="26.5"):
    return FeedRecord("ipsw.me", device, version, buildid, "2026-05-11T17:47:53Z", "https://example/u")


def test_no_change_when_buildid_matches_previous():
    state = WatcherState.empty()
    state.record("iPhone15,2", buildid="23F77", version="26.5", observed_at="t", url=None)

    verdict = decide({"iPhone15,2": make_record()}, state, ["26.5"])

    assert verdict.overall == DECISION_NO_CHANGE
    assert verdict.per_device[0].decision == DECISION_NO_CHANGE
    assert verdict.per_device[0].previous_buildid == "23F77"


def test_new_build_with_cross_reference_passes():
    state = WatcherState.empty()
    state.record("iPhone15,2", buildid="23E254", version="26.4.1", observed_at="t", url=None)

    verdict = decide({"iPhone15,2": make_record()}, state, ["26.5"])

    assert verdict.overall == DECISION_NEW_BUILD
    dv = verdict.per_device[0]
    assert dv.decision == DECISION_NEW_BUILD
    assert dv.previous_buildid == "23E254"
    assert dv.current_buildid == "23F77"
    assert dv.cross_referenced is True


def test_new_build_without_cross_reference_is_unverified():
    state = WatcherState.empty()
    state.record("iPhone15,2", buildid="23E254", version="26.4.1", observed_at="t", url=None)

    verdict = decide({"iPhone15,2": make_record()}, state, ["25.0", "24.7"])

    dv = verdict.per_device[0]
    assert dv.decision == DECISION_UNVERIFIED
    assert verdict.overall == DECISION_UNVERIFIED
    assert "cross-reference" in dv.detail


def test_first_observation_of_unseen_device_is_new_build():
    """When we've never seen a device before, treat its current build as new."""
    state = WatcherState.empty()
    verdict = decide({"iPhone15,2": make_record()}, state, ["26.5"])
    dv = verdict.per_device[0]
    assert dv.decision == DECISION_NEW_BUILD
    assert dv.previous_buildid is None


def test_feed_error_does_not_clobber_state():
    state = WatcherState.empty()
    state.record("iPhone15,2", buildid="23F77", version="26.5", observed_at="t", url=None)

    verdict = decide(
        {"iPhone15,2": FeedError("ipsw.me", "iPhone15,2", "timeout")},
        state,
        ["26.5"],
    )

    assert verdict.overall == DECISION_FEED_ERROR
    assert verdict.feed_errors == ["ipsw.me:iPhone15,2: timeout"]

    # Commit must not overwrite the known buildid with None.
    commit(verdict, state)
    assert state.previous_buildid("iPhone15,2") == "23F77"


def test_commit_persists_new_build():
    state = WatcherState.empty()
    state.record("iPhone15,2", buildid="23E254", version="26.4.1", observed_at="t", url=None)

    verdict = decide({"iPhone15,2": make_record()}, state, ["26.5"])
    commit(verdict, state)

    assert state.previous_buildid("iPhone15,2") == "23F77"


def test_overall_rolls_up_to_worst_severity():
    state = WatcherState.empty()
    state.record("Mac15,3", buildid="25E1", version="26.4", observed_at="t", url=None)

    records = {
        # Device 1: matches → no_change
        "iPhone15,2": FeedRecord("ipsw.me", "iPhone15,2", "26.5", "23F77", None, None),
        # Device 2: differs and cross-references → new_build (severity 3)
        "Mac15,3": FeedRecord("ipsw.me", "Mac15,3", "26.5", "25F71", None, None),
        # Device 3: feed error
        "iPad14,3": FeedError("ipsw.me", "iPad14,3", "boom"),
    }
    # Pre-record iPhone15,2 so it shows as no_change.
    state.record("iPhone15,2", buildid="23F77", version="26.5", observed_at="t", url=None)

    verdict = decide(records, state, ["26.5"])
    assert verdict.overall == DECISION_NEW_BUILD  # new_build outranks feed_error and no_change


def test_mixed_unverified_and_no_change_rolls_up_to_unverified():
    state = WatcherState.empty()
    state.record("A,1", buildid="aaa", version="1.0", observed_at="t", url=None)
    state.record("B,1", buildid="bbb", version="2.0", observed_at="t", url=None)

    records = {
        "A,1": FeedRecord("ipsw.me", "A,1", "1.0", "aaa", None, None),       # no change
        "B,1": FeedRecord("ipsw.me", "B,1", "9.9", "zzz", None, None),       # new, no x-ref
    }
    verdict = decide(records, state, ["1.0", "2.0"])
    assert verdict.overall == DECISION_UNVERIFIED


def test_decide_does_not_mutate_state():
    state = WatcherState.empty()
    state.record("iPhone15,2", buildid="23E254", version="26.4.1", observed_at="t", url=None)
    snapshot = dict(state.by_device["iPhone15,2"])

    decide({"iPhone15,2": make_record()}, state, ["26.5"])
    # state.record was NOT called on a new-build decide — only commit() persists.
    assert state.by_device["iPhone15,2"] == snapshot
