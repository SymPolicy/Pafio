# pafio Integration Tests

**Purpose:** Describe the black-box integration tests that validate `pafio` against external dependencies such as a published `styio` executable or a shared registry origin through public contracts only.

**Last updated:** 2026-11-24

## Offline resolution black-box gate

`scripts/offline-resolution.py` runs the built `pafio` executable against a
synthetic path-dependency project with no network access and no compiler. It
asserts exit codes and standard output for a successful offline `sync`, a
`--locked` verification, `tree` and `metadata --json`, plus rejections for a
missing path dependency, a missing lockfile and a tampered lockfile. CTest
registers it unconditionally as `pafio_blackbox_offline_resolution`.

## Requirements

- Explicitly select the real compiler with `--styio-bin` (or `PAFIO_TEST_STYIO_BIN` for CTest) for scenarios that need a compiler.
- Create an isolated temporary project workspace per test.
- Create an isolated temporary `PAFIO_HOME` per test.
- Use only fixture files under `fixtures/`.
- Never read compiler source files directly.

## Owner Contract Gates

- `pafio_workflow_gate`
- `pafio_extractability_gate`
- Styio compile-plan interoperability

Primary preflight entry:

```text
./scripts/preflight-readiness-check.py --styio-bin /absolute/path/to/styio
```

## Permanent real workflow

`scripts/styio-interface-gate.py --task-resource --require-compile-plan` drives
real Pafio check/build/test/run with the selected real Styio compiler. It uses
one project copied from `fixtures/task-resource/`; `--work-dir` retains it for
review. Each command asserts current output ownership, error
recovery and compiler identity, with offline/locked/frozen and dry-run coverage.
Two actual concurrent Pafio builds check independent output ownership. The same
mandatory gate covers opt-in static snapshots, retained-parent delta publication,
unreadable-parent full-snapshot fallback, runtime-only observation, and observed
success/error/repaired-success with current session and task-settlement evidence. Fake
interop scripts test gate plumbing only; they do not establish real E2E.

Configure CMake with `-DPAFIO_TEST_STYIO_BIN=<selected-compiler>` to register
`pafio_task_resource_real_workflow`. If unset, that external-candidate test is
not registered, not passed. This gate does not replace the full Pafio regression.
