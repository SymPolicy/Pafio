# ADR-0007: Pafio Delivery Gates

**Purpose:** Require executable evidence for Pafio’s local workflows and public interfaces.

**Last updated:** 2026-07-30

## Status

Accepted.

## Decision

Focused checks validate each changed Pafio domain. Pafio’s regression tests
external compiler discovery, compile plans, metadata v1, workflow JSON, and
registry client behavior through public interfaces. Run the complete Pafio
regression after focused checks pass.

## Consequences

Documentation must not claim untested compatibility. A failed required Pafio
check blocks its delivery.
