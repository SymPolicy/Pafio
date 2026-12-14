# pafio Tests

**Purpose:** Define the split between `pafio` unit tests and black-box integration tests, with strict environment and cache isolation.

**Last updated:** 2026-12-14

## Test Classes

- `unit/` covers repository scripts and fixture-level policies.
- native `C++20` coverage under the CMake test target is authoritative for product behavior.
- `pafio_process_tests` is the independent native process-contract target. Its
  executable also supplies its child-process fixtures, including Windows
  argument, environment, pipe, handle-inheritance, and Job Object scenarios.
- `integration/` exercises the Pafio CLI, including offline resolution and project workflows.

## Isolation Rules

- Every test run must set a fresh temporary `PAFIO_HOME`.
- Select an installed compiler explicitly for Pafio commands that invoke one.
- Tests must not write into the repository root except under explicit temporary directories created for the run.

Use focused CTest filters during implementation.
Fixtures and logs must not contain credentials or backend runtime data.

Build `pafio_process_tests`, then run CTest with `-R '^PortableProcess\.'`.
On Windows multi-configuration builds, select the same `--build-config` as the
build. This focused target also runs in the explicitly dispatched Windows lane;
`native_process_only=true` selects that lane for adaptation work.
