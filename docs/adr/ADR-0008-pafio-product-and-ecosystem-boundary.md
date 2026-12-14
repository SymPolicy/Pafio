# ADR-0008: Pafio Product and Ecosystem Boundary

**Purpose:** Define Pafio's public package and project workflow boundaries.

**Last updated:** 2026-12-14

## Status

Accepted.

## Context

The trusted dependency kernel is necessary but not a complete user-facing product.
The package manager does not implement managed compiler installation or a
registry server.

## Decision

Pafio is the Styio ecosystem's Cargo/CMake-style package manager and project workflow
entry. It owns manifests, locks, resolution, project creation, dependency sync, metadata,
build orchestration, vendoring, packaging, and publishing.

Styio is installed externally. Pafio discovers it through `--styio-bin`, then
`PAFIO_STYIO_BIN`, then `styio` on `PATH`; Pafio never installs, updates, switches, pins,
builds, or caches the compiler.

Pafio hands the plan to Styio for compilation. Clients consume Pafio metadata
and command results instead of reading the package manager's private state.

The public identity changes to Pafio once, with no legacy aliases or data migration.

## Consequences

Every compiler workflow performs the same sync transaction first. Metadata is a narrow
project snapshot rather than an editor or cloud aggregate. Existing legacy project files
and caches are intentionally not migrated.
