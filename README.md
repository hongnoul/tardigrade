# tardigrade

> A self-adapting, personal-use iMessage client. Survives Apple's hostile environment the way its namesake survives vacuum, radiation, and dehydration — by going dormant when broken, re-deriving itself when it wakes, and never trying to be a public service.

Runs anywhere Python 3.11+ and a Linux/macOS/BSD userland exist. The signing backends have heavier requirements (Darling or qemu-user for the emulated path; nothing extra for native ports), but the orchestrator, harness, and agent are portable.

**Status:** scaffold + working L4 build-id watcher (29/29 tests passing, verified live against Apple feeds). Everything below L4 is design-stage. See [docs/DESIGN.md](docs/DESIGN.md) and [ROADMAP.md](ROADMAP.md).

## Try the working slice (no install needed)

```
git clone https://github.com/hongnoul/tardigrade && cd tardigrade
python -m venv .venv && .venv/bin/pip install pytest
.venv/bin/python -m pytest tests/ -v          # 29 tests, all pure Python stdlib
PYTHONPATH=src .venv/bin/python -m tardigrade.watcher.cli --device iPhone15,2 --device Mac15,3
```

Exit codes: `0` no change, `1` feed degraded, `2` unverified new build (manual review), `3` verified new build (wake L3).

## Why

Apple's iMessage gatekeeping is a moving target: hardware-rooted device certificates, obfuscated signing binaries that rotate with every macOS release, and server-side behavioral fingerprinting. Every previous Mac-free client (Beeper Mini, pypush-as-service) was killed within weeks not because the protocol is uncrackable, but because *services* are easy to anomaly-detect.

tardigrade flips the framing: **one user, one identity, one device's worth of traffic, forever.** An LLM-driven reverse-engineering loop adapts the client to each Apple update; an emulation fallback keeps the lights on between adaptations.

## Layers

```
L5  orchestrator/  long-running daemon, state machine, hot-swap
L4  (in orch.)     watchers — release feed, health, APNs telemetry
L3  agent/         LLM-driven RE loop: diff binaries, propose port, test
L2  harness/       smoke tests, differential validators, canary contacts
L1  runtime/       iMessage client w/ pluggable signing backend
L0  knowledge/     versioned Ghidra DBs, past algorithms, postmortems
```

## Quick start (when MVP lands)

```
pipx install tardigrade            # or: pip install --user tardigrade
tardigrade init                    # configures state dir + Apple ID
tardigrade run                     # foreground; or use the systemd unit
tardigrade-msg send +155****4567 "hello"
```

Distro-specific install paths (AUR, Homebrew, Nix, Docker) live under `packaging/` and are best-effort contributions — none of them are the source of truth.

## Scope & non-goals

- **In scope:** personal use, single Apple ID. Any Linux distro, macOS, *BSD.
- **Out of scope:** SaaS, multi-tenancy, anything that puts >1 identity behind a single IP.

## License

Mixed (see each subdir):
- `runtime/`, `harness/`, `orchestrator/`: MIT
- `agent/`: AGPL-3.0
- `knowledge/`: not distributed in this repo

## Acknowledgements

Stands on the shoulders of [pypush](https://github.com/JJTech0130/pypush), [Darling](https://www.darlinghq.org/), and everyone who has poked at Apple's stack and written it down.
