# Pafio Registry Audit 2026-04-22

**Purpose:** Record the findings and disposition of the registry review.

**Last updated:** 2026-04-22

**Scope:** Registry v2 archive intake, trust-chain verification and bounded I/O.

**Status:** Closed in this worktree.

## Findings

| ID | Severity | Area | Finding | Evidence | Closure |
|----|----------|------|---------|----------|---------|
| PAFIO-REG-001 | High | Archive extraction | Tar manifest discovery accepted non-canonical member names and silently chose the first `pafio.toml` candidate. That let a crafted archive control which manifest was trusted, including traversal-style member names and duplicate manifest locations. | `src/pafio_registry_v2/publisher.py:36-59` | Fixed by rejecting non-canonical tar member paths and requiring exactly one manifest candidate. |
| PAFIO-REG-002 | Medium | Remote trust-chain reads | HTTP/HTTPS registry fetches had no read timeout, so a stalled mirror could block verification indefinitely. | `src/pafio_registry_v2/validator.py:27-94` | Fixed by adding a bounded HTTP read timeout and surfacing timeout failures as `RegistryV2Error`. |
| PAFIO-REG-003 | Medium | Input handling | A read could stall indefinitely. | Input handling review | Fixed by bounding the read and adding regression coverage. |

## Verification

Passed after the fixes:

1. `python3 -m unittest tests.unit.test_registry_v2`
2. `bash tests/interop/registry-v2-http-read.sh scripts/pafio`
3. Targeted bounded-read regression.

## Residual Risk

The fixes addressed archive-manifest ambiguity and stalled reads. They did not
establish a broader security guarantee beyond those findings.
