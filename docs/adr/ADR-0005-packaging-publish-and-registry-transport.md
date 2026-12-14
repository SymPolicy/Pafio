# ADR-0005: Packaging, Publish Client, and Registry Ownership

**Purpose:** Define Pafio's responsibilities for package archives and registry requests.

**Last updated:** 2026-12-14

## Status

Accepted as revised by ADR-0008.

## Context

Deterministic package archives and publish validation are project lifecycle
operations. Registry storage, write authorization and promotion are not.

## Decision

Pafio owns `vendor`, deterministic `pack`, publish preflight, registry trust, and
the `publish` client. Package archives and registry dependencies use immutable
content identities.

Pafio contains no production registry server. Non-dry-run publication requires
the complete publish endpoint. Pafio does not construct a service route.

## Consequences

Filesystem sources are for reads, not publish targets. To validate a package
without sending it, use `pafio publish --dry-run`.
