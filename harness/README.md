# harness/ — L2

Health oracle and differential test runner.

## Two jobs

1. **Smoke tests** (`smoke/`): run every 15 min, exercise the live client end-to-end. Emit `health.json`.
2. **Differential validators** (`differential/`): compare a candidate signing backend against the reference (`emulated-macos`) byte-for-byte across N synthetic inputs. Gate for L3-produced backends.

## Status

Scaffold only. To do:

- [ ] `smoke/connect.py` — APNs connect check
- [ ] `smoke/ids_handshake.py` — IDS registration check
- [ ] `smoke/self_message.py` — send-to-self round trip
- [ ] `smoke/canary.py` — send to a configured real-device burner Apple ID
- [ ] `differential/runner.py` — driver that hits two backends with the same `ValidationRequest`s and asserts equality
- [ ] `health.json` schema in `schemas/`

## Canary contacts

Configured in `~/.config/tardigrade/canaries.json`. Never commit real Apple IDs.
