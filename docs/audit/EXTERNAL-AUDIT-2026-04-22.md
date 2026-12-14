# External Audit 2026-04-22

**Purpose:** Record the external audit pass over `pafio`.

**Last updated:** 2026-04-24

## Scope

Reviewed Pafio package management, registry handling, resolution, toolchains and process lifecycles.

## Summary

The codebase is broadly organized along the expected boundaries:

- manifest and resolver logic stay mostly isolated in `PafioManifest` and `PafioResolve`
- managed toolchain state is modeled explicitly in `PafioToolchain` and `PafioTool`
- subprocess handling is centralized in `PafioCore::Process`
- registry v2 archive handling and remote reads were reviewed together

The first finding was closed during this pass. The review recorded a fix for
sensitive path disclosure and bounded input handling, with regression coverage.

Parallel shards then closed additional registry, process, and subprocess-lifecycle issues:

- [Pafio Registry Audit 2026-04-22](./agent-findings/pafio-registry-2026-04-22.md) covered archive manifest checks and bounded reads.
- [pafio-core-process audit shard - 2026-04-22](./agent-findings/pafio-core-process-2026-04-22.md) removes the `git archive` 1 MiB capture path and fixes the bidirectional process I/O deadlock window.
- [PAFIO Subprocess Timeout Audit - 2026-04-22](./agent-findings/pafio-subprocess-timeouts-2026-04-22.md) adds scoped wall-clock timeouts across runtime git, tar, curl, source-build, compiler, and registry helper subprocesses.

## Findings

| Severity | Area | Finding | Status | Evidence / Action |
|---|---|---|---|---|
| High | Data handling | Diagnostic output and input limits needed hardening. | Fixed in this audit | Path redaction and size checks were added and regression tested. |
| High | Registry v2 archive intake | Tar manifest discovery accepted non-canonical member paths and silently selected the first manifest candidate. | Fixed in this audit | Updated `src/pafio_registry_v2/publisher.py` to require canonical member names and exactly one `pafio.toml`; covered by `tests/unit/test_registry_v2.py`. |
| High | Process lifecycle | Large `git archive` snapshots could be truncated by the 1 MiB `RunProcess` stdout cap, and synchronous stdin writes left a bidirectional I/O deadlock window. | Fixed in this audit | `src/PafioResolve/Resolver.cpp` now archives directly to output; `src/PafioCore/Process.cpp` writes stdin through the poll loop. Native regressions cover both paths. |
| High | External subprocess lifecycle | Resolver, source-build, registry, compiler, and registry-v2 helper subprocesses did not consistently have explicit wall-clock timeouts. | Fixed for scoped runtime paths | Shared timeout constants now cover key git/tar/curl/cmake/compiler/helper subprocesses. `ProcessTests.TimesOutWhenChildKeepsProducingOutput` covers the wall-clock timeout. |
| Medium | Error handling | Error reporting needed further review. | Tracked | Recorded for follow-up on 2026-04-22. |
| High | Audit governance | The ignored open defect record was moved to durable tracked planning work, so the external audit defect queue can be empty without losing the unresolved findings. | Fixed by migration | Tracked in [Pafio Audit Backlog 2026-04-22](../plan/repository-delivery-convergence/Evidence.md); verify by running `python3 scripts/submit-gate.py --profile ci --json`. |
| Low | Test coverage | Regression coverage was missing for the data-handling fix. | Fixed in this audit | Added redaction and oversized-input tests. |

## Design / State Machine Notes

- Manifest validation is strict about package identity, semver, and source-kind selection.
- Resolver behavior follows explicit graph, lock, and planning stages, with negative-path tests for ambiguous target selection and mixed-edition graphs.
- Toolchain state is modeled as a file-backed lifecycle, and the CLI tests cover set/use/pin transitions.
- Process execution now has stronger timeout, truncation, and bidirectional I/O coverage; the implementation is structured around a single request/result contract.

## Verification

Completed during this audit:

- targeted regression coverage for the data-handling changes

## Residual Risk

The fixes did not close all findings. Error reporting, timeout configuration
and curl-specific transfer behavior remained follow-up items in the
2026-04-22 review.
