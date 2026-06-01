# tardigrade design

Long-form architecture lives in the project Obsidian note. This file is the canonical short version that ships with the repo.

## Threat model

- **Adversary:** Apple. Rotates validation algorithms ~quarterly, blacklists hardware IDs, anomaly-detects connection patterns, can ban Apple IDs.
- **Acceptable failures:** hours-to-days outages during Apple updates; occasional Apple ID rotation; manual checkpoint when LLM confidence is low.
- **Hard constraint:** one identity per IP. The moment we scale past that, anomaly detection wins.

## Portability

Nothing in tardigrade is distro-specific. The implementation language is Python (orchestrator, harness, agent, runtime) with optional Rust ports under `runtime/src/backends/native/`. Per-distro packaging (PKGBUILD, deb, Homebrew formula, Nix derivation, Containerfile) lives under `packaging/` and is best-effort — the source of truth is `pip install tardigrade`. The only hard host requirements are Python 3.11+, OpenSSL, and (for the `emulated-macos` backend) either Darling or qemu-user.

## Components

### L1 — runtime/
The actual client. Fork of pypush with the validation/signing code extracted behind a gRPC interface (`SigningBackend`). Implementations:

- `emulated-macos` — runs the real Apple binary under Darling or QEMU-user. Always-available fallback.
- `native-port` — Rust/Python reimplementation produced by L3. Faster, version-pinned.
- `harvested-blob` — pre-signed blob pool from a real Mac. Last resort, finite supply.

The runtime exposes a local Unix socket for the CLI (`tardigrade-msg`) and an optional Matrix appservice (`tardigrade-matrix`).

### L2 — harness/
Health and correctness oracle.

- Smoke tests every 15 min: APNs connect, IDS handshake, self-message round-trip, canary contact ping.
- Differential tests: when L3 ships a new `native-port`, compare its output against `emulated-macos` byte-for-byte over N inputs before promoting.
- Emits `health.json` consumed by L5.

### L3 — agent/
LLM-driven RE loop. Wakes on L4 events.

1. `scripts/fetch-macos.sh` — pull new IPSW from Apple CDN via the `ipsw` tool.
2. `scripts/extract-binaries.sh` — pull `identityservicesd`, `apsd`, `IDSFoundation`, etc.
3. `agent/diff.py` — bindiff against last-known-good in L0; output changed function list.
4. `agent/propose.py` — feed diffs + decompiled C to an LLM, get back a Python/Rust port of changed functions.
5. `agent/validate.py` — invoke L2 differential tests. Promote to staging only on pass.

Sandboxed: container with no network egress except to Apple CDN. Read access to L0; write access only to a staging branch.

### L4 — watchers
Three independent signals, all in `orchestrator/`:

- `health` — L2's `health.json` going red.
- `release` — RSS poller on Apple developer + ipsw.me; new build → preemptive wake.
- `telemetry` — count of APNs 401/403 over rolling window.

### L5 — orchestrator/
systemd user daemon. State machine: `HEALTHY → DEGRADED → ADAPTING → STAGING → PROMOTED`. Handles hot-swap of signing backends, Apple ID rotation pool, behavioral pacing (human-hour sleeps, send jitter).

### L0 — knowledge/
**Not in this repo.** Versioned externally (DVC or git-lfs on a private remote). Contains Ghidra projects per Apple binary version, past algorithm reimplementations, postmortems, captured real-Mac PCAPs.

## Component contracts

### SigningBackend (gRPC)

```proto
service SigningBackend {
  rpc GenerateValidation(ValidationRequest) returns (ValidationResponse);
  rpc Health(HealthRequest) returns (HealthResponse);
}
```

`ValidationRequest` carries the nonce + push token; backend returns the opaque blob APNs expects. This is the single seam that makes hot-swap possible.

### Health (HTTP/JSON, orchestrator-local)

`GET /health` → `{ "status": "healthy|degraded|adapting", "backend": "emulated-macos", "last_success": "...", "checks": {...} }`

## Phased rollout

- **P0** bootstrap pypush on Arch, Darling/QEMU running identityservicesd. (1–2w)
- **P1** decouple: implement `SigningBackend` gRPC, port pypush to use it. (1w)
- **P2** observe: L2 smoke tests + L4 watchers, detect-only (manual response). (2w)
- **P3** adapt: L3 agent, starts semi-autonomous (human review of LLM ports). (3–4w)
- **P4** orchestrate: L5 daemon, packaging, hot-swap, ID rotation, pacing. (1–2w)
- **P5** harden: multi-region egress, behavioral fuzzers.

## Non-goals (reiterated)

- Public service. Don't.
- Multi-account behind one IP.
- Pretending this is legal under DMCA §1201 in all jurisdictions. It probably isn't. Use accordingly.
