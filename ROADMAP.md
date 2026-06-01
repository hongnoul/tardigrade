# roadmap

## Phase 0 — bootstrap (you are here)

- [x] repo scaffold
- [ ] vendor pypush as a subtree under `runtime/vendor/pypush`
- [ ] get pypush running on Arch against current Apple stack (1 working send/recv)
- [ ] capture a baseline PCAP from a real Mac (bootstrap canary)
- [ ] document Darling install steps in `docs/DARLING.md`

## Phase 1 — decouple

- [ ] finalize `SigningBackend` proto v1
- [ ] reference `emulated-macos` backend wrapping Darling/qemu-user
- [ ] rip pypush's inline validation, route through gRPC
- [ ] verify parity (send/recv still works) end-to-end

## Phase 2 — observe

- [ ] L2 smoke tests + `health.json`
- [ ] L4 watchers (health, release feed, telemetry)
- [ ] alerting hook (Discord/Telegram webhook)

## Phase 3 — adapt

- [ ] Ghidra headless wrapper + MCP server
- [ ] L3 diff pipeline (old binary → new binary → changed funcs)
- [ ] LLM proposal loop (semi-autonomous: human reviews each port)
- [ ] differential test gate
- [ ] graduate to autonomous after N successful cycles

## Phase 4 — orchestrate

- [ ] L5 FSM, hot-swap, Apple ID rotation, behavioral pacing
- [ ] PKGBUILD + systemd unit polish
- [ ] AUR submission

## Phase 5 — harden

- [ ] multi-egress (Tailscale exit nodes)
- [ ] behavioral fuzzers (does our traffic look like a real iPhone?)
- [ ] postmortem auto-publishing (sanitized)
