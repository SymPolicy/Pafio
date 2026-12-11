# ADR-0005: Packaging, Publish Client, and Registry Ownership

**Purpose:** Record the split between Pafio package lifecycle clients and registry services.

**Last updated:** 2026-07-30

## Status

Accepted as revised by ADR-0008.

## Context

Deterministic package archives and publish validation are project lifecycle
operations, while registry storage, control-plane policy, promotion, and hosted
availability are service responsibilities.

## Decision

Pafio owns `vendor`, deterministic `pack`, publish preflight, registry trust, and
the `publish` client. Package archives and registry dependencies use immutable
content identities.

The registry operator owns server storage, write authorization, promotion, and
operational policy. Pafio contains no registry server.

## Consequences

Pafio client tests use bounded fixtures. Publishing targets a configured
registry and does not change server ownership.
