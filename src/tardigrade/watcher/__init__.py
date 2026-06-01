"""L4 — feed watcher.

Polls Apple update sources, persists last-seen build IDs, and emits structured
verdicts the orchestrator consumes. This is the build-ID layer of L4. The next
layer up (binary-level diff via ipsw remote extract) is in scripts/relevance-filter.py
and gets folded in once we've verified end-to-end on a live update.
"""
