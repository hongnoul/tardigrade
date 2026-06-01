# Surface of interest

> What tardigrade actually cares about across Apple updates. Anything outside this list, we ignore.

The L4 watcher fires only when one of these artifacts changes between builds. Everything else (Safari, WebKit, kernel, drivers, Photos, Mail, …) is noise from our perspective.

## Primary targets (validation pipeline)

These produce or sign the APNs validation blob. A change here means L3 must run.

| Binary / Framework | Path (macOS) | Why we watch it |
|---|---|---|
| `identityservicesd` | `/System/Library/PrivateFrameworks/IDS.framework/identityservicesd.app/Contents/MacOS/identityservicesd` | Driver of IDS registration; orchestrates calls into signing. |
| `apsd` | `/System/Library/PrivateFrameworks/ApplePushService.framework/apsd` | The APNs connection daemon. Owns the push-token handshake. |
| `IDSFoundation` | `/System/Library/PrivateFrameworks/IDSFoundation.framework/IDSFoundation` | Shared IDS primitives, struct layouts, key derivation helpers. |
| `IMFoundation` | `/System/Library/PrivateFrameworks/IMFoundation.framework/IMFoundation` | iMessage-specific framing; less likely to change but feeds into signing payloads. |
| `IMCore` | `/System/Library/PrivateFrameworks/IMCore.framework/IMCore` | iMessage state machine; relevant for behavioral pacing fingerprinting. |

## Secondary targets (attestation / nac stack)

These produce hardware-attestation inputs the validation blob ultimately depends on. Changes here are rarer but catastrophic when they happen.

| Binary | Path | Why |
|---|---|---|
| `AppleAccount` | `/System/Library/PrivateFrameworks/AppleAccount.framework/AppleAccount` | Apple ID auth glue that hands tokens to IDS. |
| `gss-server` / `Heimdal` | `/System/Library/Frameworks/Kerberos.framework/...` | GSS-API surface used by some Apple auth flows; usually stable. |
| `commcenter` | `/usr/libexec/CommCenter` | Cellular-side, but it provides SIM-attested inputs IDS sometimes references. iOS-only. |

## Tertiary signals (server-side behavior we can only infer)

Apple-side changes we can't diff because we don't have the server source. These show up as L4 telemetry signals only:

- New APNs error codes we've never seen before
- Changes to IDS endpoint URLs (capture from emulated-macos's outbound)
- New required headers in registration requests

## Out of scope (explicit ignore list)

Don't trigger on changes to:
- WebKit, Safari, JavaScriptCore
- Mail, Photos, Music, TV, anything user-facing
- Kernel, drivers, firmware (we run in userland against APNs over TLS)
- Localization, fonts, icons
- Beta/seed channels (we only track release builds)

## How the filter actually works

1. L4 sees a new buildid on ipsw.me.
2. Using `blacktop/ipsw`, range-fetch *only* the dyld_shared_cache containing the binaries above. Avoids the full ~10–20GB IPSW download.
3. Extract the targeted binaries, hash them.
4. Compare hashes against `knowledge/manifest.json` (last-known-good per binary).
5. If **any primary target hash changed** → wake L3.
6. If only secondary targets changed → notify human, don't auto-RE (lower confidence, manual review).
7. If nothing on this list changed → log "Apple update XYZ did not touch our surface" and stay HEALTHY.

This is the single most important cost-control mechanism in the project: most of Apple's quarterly updates touch zero binaries on this list. We don't want to be spending LLM tokens on Safari changes.
