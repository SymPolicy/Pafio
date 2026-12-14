# Pafio Product and Ecosystem Convergence Evidence

**Purpose:** Record the Pafio revision, checks, and conclusions from the completed delivery.

**Last updated:** 2026-07-30

No evidence is recorded until its gate passes. Records exclude credentials,
private paths, user information, and backend runtime data.

## SSOT convergence regression

- Gate: focused regression passed; independent audit correction applied
- Recorded at: `2026-07-30T10:54:30Z`
- Command digests:
  - `d4bbb0945c1a1c73a6fe594c02a42560899a8c3df3752518b8f44d9dc767245d`
  - `4f9cc27bc72718b087c25ac27966dc2508259ede9e8bf0a3cc382e90134755bf`
- Contract digest: `5afb6ba6087d683d4305bca890cd48b7ec9bc83c606162756809f2def962e251`
- Content fingerprint: `cf8b851efd82ed7b6e572733fe0669e5e8a776a3a8edfda419ca218486b9f124`
- Result: manifest validation and documentation audit both reported zero issues.

## Pafio product surface regression

- Gate: focused configure, build, and product-surface regression passed; independent audit passed
- Recorded at: `2026-07-30T11:58:51Z`
- Contract digest: `37f95adf776809c532d11a2b66a60a3bde074783fe60b60884089559eb20efd9`
- Content fingerprint: `905bbcbc261a17c24b5bef189ca1e4db4a18c8fd62afabef9b49b9bf514ecdb6`
- Result: the retained command surface, shared sync workflow, metadata v1,
  external Styio discovery, read-only doctor, and package lifecycle passed.

## Pafio revision at cutover

The historical cutover checks passed. The revision below identifies the
Pafio source tested at the time.

| Repository | Revision |
| --- | --- |
| Pafio | `ec1a6ae9eb35a0ce54cdc6966944bfa4b0b98df3` |

Pafio exposed project metadata and workflow results without requiring
consumers to read its private home state.

## Atomic identity cutover

The one-time inventory of committed Pafio content and file names found no
retired identity matches or compatibility artifacts. It was not retained as
a permanent gate.

## Maintained Pafio regression

| Repository | Result |
| --- | --- |
| Pafio | 116 tests, 0 failures; 2 optional external-fixture cases skipped |

## Pafio project workflow results

- Cold `pafio new` and `pafio build`: passed
- Frozen rebuild: passed without changing lock or resolution bytes
- Metadata v1: exactly package, workspace, dependencies, targets, lock,
  resolution, and vendor
- Compile-plan handoff: exercised with the published compiler interface

## Documentation and plan closure

- Delivery manifest validation: passed with zero issues
- Repository-local documentation and lifecycle gate: passed
- Documentation contract checks passed at the recorded revision.
- Repository hygiene and Markdown diff checks: passed
