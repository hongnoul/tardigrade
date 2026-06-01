# agent/ — L3

LLM-driven reverse-engineering loop. Wakes when L4 reports a break. Goal: produce a new `native-port` signing backend that passes L2's differential tests.

## Pipeline

```
fetch IPSW ─▶ extract binaries ─▶ diff vs last-known-good
                                          │
                                          ▼
                              LLM proposes function ports
                                          │
                                          ▼
                              compile + run in sandbox
                                          │
                                          ▼
                                L2 differential test
                                  │            │
                               pass            fail ──▶ retry (max N), else fall back to emulated-macos
                                  │
                                  ▼
                       open PR to runtime/ staging branch
```

## Layout

```
agent/
  scripts/        shell wrappers (fetch-macos.sh, extract-binaries.sh)
  src/            diff.py, propose.py, validate.py, promote.py
  prompts/        LLM system + task prompts (versioned!)
  sandbox/        Containerfile + nsjail policy
  tests/          tests for the agent itself
```

## Inputs and outputs

- **Reads:** L0 (knowledge base) for prior Ghidra projects and algorithm history.
- **Writes:** a staging branch in `runtime/` with a candidate `native-port` backend. Never to main directly.

## Safety

- Container has no network egress except `developer.apple.com` and `ipsw.me`.
- Anthropic/OpenAI API keys via host-side proxy only; agent process never sees them in env.
- All LLM prompts and responses logged to L0 for postmortem.

## Status

Scaffold only. The hardest layer; expect to iterate.
