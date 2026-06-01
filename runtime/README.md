# runtime/ — L1

iMessage client. Fork of [pypush](https://github.com/JJTech0130/pypush) with the validation/signing code lifted into a pluggable gRPC backend.

## Status

Scaffold only. To do:

- [ ] vendor pypush as a git subtree
- [ ] define `SigningBackend` proto (see `proto/signing.proto`)
- [ ] strip pypush's inline validation generator, replace with gRPC client
- [ ] CLI: `tardigrade-msg send <handle> <text>`, `tardigrade-msg recv --follow`
- [ ] Matrix appservice mode (stretch)

## Layout

```
runtime/
  proto/         protobuf definitions
  src/           Python client (will absorb pypush)
  cli/           tardigrade-msg entry point
  tests/         unit tests (network-mocked)
```
