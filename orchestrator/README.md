# orchestrator/ — L5 (and L4 watchers live here too)

Long-running daemon. Owns the state machine, watchers, hot-swap, Apple ID rotation, behavioral pacing.

## State machine

```
HEALTHY ──L4 break──▶ DEGRADED ──spawn L3──▶ ADAPTING
   ▲                                              │
   │                                              ▼
   │                                          STAGING (shadow traffic)
   │                                              │
   └──────── differential pass ◀──────────────────┘
                                                  │
                                              PROMOTED ──▶ HEALTHY
```

## Watchers (L4)

- `watchers/health.py` — polls `harness/health.json`
- `watchers/release.py` — RSS feed of new Apple builds
- `watchers/telemetry.py` — rolling APNs error rate

## Behavioral pacing

- Quiet hours (configurable; default 01:00–07:00 user local time)
- Send jitter ±2s
- Max N messages/minute, M registrations/day
- Sleep the client when L1 reports the user is idle (X11/Wayland idle hint via `dbus`)

## Apple ID rotation

`config/apple-ids.json` — pool of pre-warmed IDs. Active ID rotated on:
- explicit ban detection (APNs 410 / IDS-specific error codes)
- monthly schedule (paranoia)
- post-update if previous ID showed anomaly telemetry

## Status

Scaffold only. To do:

- [ ] systemd user unit in `packaging/systemd/tardigrade.service`
- [ ] state machine in `src/fsm.py`
- [ ] watchers as separate asyncio tasks
- [ ] CLI: `tardigrade status`, `tardigrade adapt --force`, `tardigrade rotate-id`
