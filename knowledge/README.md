# knowledge/ — L0

**Nothing in this directory is committed to the public repo.**

Contents:

- `binaries/` — extracted Apple binaries by version
- `ghidra/` — Ghidra project files per binary version
- `algorithms/` — past `native-port` implementations, indexed by Apple version range
- `pcaps/` — captured real-Mac traffic (bootstrap dataset)
- `postmortems/` — auto-generated markdown notes per adaptation cycle
- `behavior/` — empirical distributions used by L5's pacing logic

## Why not committed

DMCA §1201 exposure. Distributing reverse-engineered Apple binary structures invites takedown. Even if the structures themselves aren't copyrightable, the binaries they're derived from are.

## Where it actually lives

Locally: `~/.local/share/tardigrade/knowledge/`.

Backed up to: configurable remote (DVC over a private S3-compatible bucket, or git-lfs to a self-hosted Gitea / private Codeberg repo). Tor-only mirrors for the brave.

See `docs/KNOWLEDGE.md` (TODO) for the bootstrap procedure.
