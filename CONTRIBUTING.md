# contributing

This is a personal-use project. PRs are welcome but please read this first.

## Hard rules

1. **No code that turns this into a service.** Anything supporting multiple identities behind one IP, hosted relays, or shared validation pools will be closed. Apple's anomaly detection is the unwinnable game; tardigrade only survives by staying single-user.
2. **No committing Apple binaries, decompiled C, or Ghidra projects to this repo.** All such artifacts live in `knowledge/` which is git-ignored. See `knowledge/README.md`.
3. **Differential tests are not optional.** Any change to a signing backend must come with reference outputs and a passing differential run.
4. **Prompts are code.** Changes under `agent/prompts/` need the same review rigor as the rest. Bad prompts produce bad ports, silently.

## Dev setup

```
./scripts/dev-bootstrap.sh
source .venv/bin/activate
pytest
```

## Style

- Python: ruff + black, type hints on public APIs.
- Rust: stable, `cargo fmt`, `cargo clippy -- -D warnings`.
- Commits: imperative present tense, no body required for trivial changes.

## Reporting issues

If you've found a way Apple is detecting tardigrade — open a private security advisory, not a public issue. The adversary reads GitHub.
