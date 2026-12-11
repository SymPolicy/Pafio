# Coordination Runbook

**Purpose:** Route Pafio changes across core, registry, compiler-contract, and delivery owners.

**Last updated:** 2026-09-08

## Mission

Keep every closure inside one Pafio product boundary and coordinate external
owners through published machine contracts.

## Module Map

```text
Core / Workflow -> Styio / Contracts
Core / Workflow -> Registry / Publish
Docs / Delivery -> all Pafio owners
Styio / Contracts -> Styio
Registry / Publish -> registry client contract
```

## Ownership Table

| Team | Runbook | Primary surface |
| --- | --- | --- |
| Core / Workflow | `CORE-WORKFLOW-RUNBOOK.md` | project and dependency transactions |
| Registry / Publish | `REGISTRY-PUBLISH-RUNBOOK.md` | registry and package lifecycle clients |
| Styio / Contracts | `STYIO-CONTRACTS-RUNBOOK.md` | compiler and machine handoff |
| Docs / Delivery | `DOCS-DELIVERY-RUNBOOK.md` | SSOT, gates, and release evidence |

## Review Matrix

Public commands and metadata require Core and Docs review. Compile-plan changes
require Core and Styio review. Registry request changes require Registry review.

## Escalation Rules

Implementation conflicts escalate to the CLI contract or accepted ADR. Compiler
behavior escalates to Styio. Do not copy external implementations into Pafio.

These review routes do not require a new user confirmation for ordinary work
already authorized by the current request. First inspect the owning contracts
and existing decisions; prepare a concrete proposal for any unresolved owner
decision. Preserve the required owner review and approval, pause only its
dependent change or cutover, and continue independent authorized work.

## Checkpoint Policy

Close one independently testable capability or scenario at a time. Run focused
tests during implementation. Follow [Post-Commit CI Checks](../specs/POST-COMMIT-CI-CHECKS.md)
for the final regression after source review and all in-scope repairs. Diagnose
failures by stage, repair ordinary in-scope defects, and run the necessary
follow-up checks. Request a developer decision only when a repair would change
the objective, a published contract, or the risk boundary.

## Release / Cutover Gates

Validate the Pafio candidate with the repository’s delivery and documentation
checks. Record only Pafio’s results in this repository.

## Handoff / Recovery

Record only revision, contract, status, and safe test evidence. Exclude
credentials, personal data, machine paths, and backend runtime payloads.
