# ADR-0007: Pafio Delivery Gates

**Purpose:** Define the repository-local evidence required for Pafio delivery.

**Last updated:** 2026-12-14

## Status

Accepted.

## Decision

Validate Pafio's CLI, metadata, compile-plan production, dependency resolution,
packaging and registry client behavior with the repository's own checks.
Use a system-installed compiler when exercising a workflow that invokes one.

## Consequences

Report only the revision, Pafio behavior and platforms actually checked.
Successful source checks do not establish platform release readiness.
