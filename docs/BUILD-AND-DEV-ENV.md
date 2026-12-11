# Pafio Build and Development Environment

**Purpose:** Define the supported local build, test, and Styio handoff workflow for Pafio contributors.

**Last updated:** 2026-08-01

## Prerequisites

- CMake 3.20 or newer
- a C++20 compiler
- Python 3
- Git
- rsync for extractability and delivery-tree validation
- a system-installed `styio` executable for compiler workflow tests

Pafio does not install or build Styio. A workflow discovers the compiler through
`--styio-bin`, then `PAFIO_STYIO_BIN`, then `styio` on `PATH`.

## Windows Path-Length Constraint

Pafio is not long-path aware on Windows: it does not prefix filesystem paths
with `\\?\` and does not ship a `longPathAware` manifest. Opting in would not
deliver reliable behavior on its own, because the same paths are also passed
to external tools (`tar`, `git`, `openssl`, `styio`) that make no long-path
guarantee, and Windows long-path support additionally requires an OS-level
opt-in that is off by default.

Effective path lengths for `PAFIO_HOME` and everything derived from it must
therefore stay within the Win32 `MAX_PATH` limit (260 characters) on Windows.
Registry checkouts alone append roughly 100 characters below `PAFIO_HOME`
(`registry/checkouts/<namespace>/<name>/<version>/<sha256>`), and atomic
staging adds up to about 45 more (`<name>.tmp.<label>.<pid>.<nonce>.<seq>`).
Keep `PAFIO_HOME` on a short path (for example `C:\pafio`) on Windows hosts.

## Native Build

```bash
cmake -S . -B build-codex -DPAFIO_BUILD_TESTS=ON
cmake --build build-codex
ctest --test-dir build-codex --output-on-failure
```

The repository wrapper builds on demand:

```bash
./scripts/pafio --help
./scripts/pafio machine-info --json
```

## Project Workflow

```bash
./scripts/pafio new hello
cd hello
pafio build
pafio run
pafio test
```

`check`, `build`, `run`, and `test` run the same dependency `sync` transaction
before invoking Styio. Use `--locked`, `--offline`, or `--frozen` to constrain
that transaction.

## Focused Validation

During implementation, run the smallest native test filter or contract gate
covering the changed surface. Run the full repository suite once after all
closures are complete.

Generated state belongs under `.pafio/` or `PAFIO_HOME`; neither location is a
source-of-truth document or an integration API.
