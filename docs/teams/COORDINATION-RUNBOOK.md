# Coordination Runbook

**Purpose:** Route Pafio changes across core, registry, compiler-contract, and delivery owners.

**Last updated:** 2026-12-14

## Mission

One maintainer defines the rules for these projects. The labels below identify
areas of responsibility and the contracts to check, not separate maintainers
or independent approval bodies.

## Module Map

```text
Core / Workflow -> Styio / Contracts
Core / Workflow -> Registry / Publish
Docs / Delivery -> all Pafio owners
```

## Ownership Table

| Team | Runbook | Primary surface |
| --- | --- | --- |
| Core / Workflow | `CORE-WORKFLOW-RUNBOOK.md` | project and dependency transactions |
| Registry / Publish | `REGISTRY-PUBLISH-RUNBOOK.md` | registry and package lifecycle clients |
| Styio / Contracts | `STYIO-CONTRACTS-RUNBOOK.md` | compiler and machine handoff |
| Docs / Delivery | `DOCS-DELIVERY-RUNBOOK.md` | SSOT, gates, and release evidence |

## Review Matrix

Review Pafio's public commands against its CLI contract, compile-plan changes
against its producer schema, and registry requests against its client contract.

## Escalation Rules

Resolve implementation conflicts using the Pafio CLI contract or accepted ADRs.
Service and compiler internals are not part of Pafio acceptance.

Use the existing contracts and decisions for ordinary authorized work.
Refer unresolved changes in direction to the maintainer before implementing
them. Keep applicable gates in force and continue independent authorized work.

## Checkpoint Policy

Close one independently testable capability or scenario at a time. Run focused
tests during implementation. Follow [Post-Commit CI Checks](../specs/POST-COMMIT-CI-CHECKS.md)
for the final regression after source review and all in-scope repairs. Diagnose
failures by stage, repair ordinary in-scope defects, and run the necessary
follow-up checks. Request a developer decision only when a repair would change
the objective, a published contract, or the risk boundary.

## Release / Cutover Gates

Use the repository's own delivery checks for the exact Pafio revision.
Record platform-specific release evidence separately.

## Handoff / Recovery

Record only revision, contract, status, and safe test evidence. Exclude
credentials, personal data, machine paths, and backend runtime payloads.
