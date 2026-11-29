# ADR-0001: Inference engines are behind a runtime abstraction

- Status: Accepted for Alpha foundation
- Date: 2026-11-15

## Decision

Define `AssistantRuntime` as Leo’s stable boundary for local and future runtime implementations. Concrete runtimes must expose a common descriptor, capability set, streaming event lifecycle, and cancellation operation.

## Context

The application includes multiple platform and native integration boundaries. Leo keeps those platform details behind a shared runtime contract rather than allowing one platform implementation to define application behavior.

## Consequences

- JARVIS UI can be retained while Hermes-specific access is removed behind the runtime boundary.
- Platform-native implementations can evolve independently without changing the shared runtime contract.
- Windows requires a real llama.cpp adapter; a host stub is not an acceptable implementation.
