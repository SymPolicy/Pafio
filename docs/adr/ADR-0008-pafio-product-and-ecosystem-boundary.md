# ADR-0008: Pafio Product and Ecosystem Boundary

**Purpose:** Record Pafio’s package management and external compiler boundaries.

**Last updated:** 2026-07-30

## Status

Accepted.

## Context

The trusted dependency kernel is necessary but not a complete user-facing product.
Compiler installation and registry service operation are outside Pafio’s remit.

## Decision

Pafio is the Styio ecosystem's Cargo/CMake-style package manager and project workflow
entry. It owns manifests, locks, resolution, project creation, dependency sync, metadata,
build orchestration, vendoring, packaging, and publishing.

Styio is installed externally. Pafio discovers it through `--styio-bin`, then
`PAFIO_STYIO_BIN`, then `styio` on `PATH`; Pafio never installs, updates, switches, pins,
builds, or caches the compiler.

Styio owns compile-plan consumption, diagnostics, receipts, and runtime events.
Consumers use the published Pafio interfaces instead of reading its private home state.

The public identity changes to Pafio once, with no legacy aliases or data migration.

## Consequences

Every compiler workflow performs the same sync transaction first. Metadata is a narrow
project snapshot rather than an editor or cloud aggregate. Existing legacy project files
and caches are intentionally not migrated.
