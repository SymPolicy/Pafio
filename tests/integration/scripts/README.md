# pafio Integration Scripts

**Purpose:** Hold black-box integration runners that execute the built `pafio` executable through its public CLI only.

**Last updated:** 2026-12-14

## Runners

- `project-workflow.py` runs Pafio against its own temporary project and
  checks CLI envelopes, lock preservation and isolated compile-plan paths.

- `offline-resolution.py` builds a synthetic offline project graph in an isolated
  workspace and `PAFIO_HOME`, then drives `sync`, `tree` and `metadata` through
  the public CLI. It asserts standard output and exit codes for one successful
  offline resolution and for missing-dependency, missing-lockfile and
  tampered-lockfile rejections. CTest registers it as
  `pafio_blackbox_offline_resolution` with `--work-dir` under the build tree.
  A supplied `--work-dir` is a container only: each invocation writes into a
  freshly created `run-*` subdirectory inside it and never deletes existing
  contents.

- `config-parity.py` compares the built native configuration reader against
  the Python reader. CTest supplies the native reader as a positional argument.
