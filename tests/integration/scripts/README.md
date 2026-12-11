# pafio Integration Scripts

**Purpose:** Hold black-box integration runners that execute the built `pafio` executable through its public CLI only.

**Last updated:** 2026-11-24

## Runners

- `offline-resolution.py` builds a synthetic offline project graph in an isolated
  workspace and `PAFIO_HOME`, then drives `sync`, `tree` and `metadata` through
  the public CLI. It asserts standard output and exit codes for one successful
  offline resolution and for missing-dependency, missing-lockfile and
  tampered-lockfile rejections. CTest registers it as
  `pafio_blackbox_offline_resolution` with `--work-dir` under the build tree.
  A supplied `--work-dir` is a container only: each invocation writes into a
  freshly created `run-*` subdirectory inside it and never deletes existing
  contents.

Each runner takes `--pafio-bin` pointing at the built executable and never
reads `pafio` internals or compiler sources.
