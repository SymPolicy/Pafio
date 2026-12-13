# pafio Integration Tests

**Purpose:** Describe the black-box integration tests that validate `pafio` against external dependencies such as a published `styio` executable or a shared registry origin through public contracts only.

**Last updated:** 2026-10-11

## Client checks

`pafio_runtime_config_parity` compares native and Python configuration values.
`pafio_blackbox_offline_resolution` exercises offline sync, lock validation,
dependency trees and metadata, including missing inputs and tampered locks.
Neither requires a compiler.

## Project workflow

Set `PAFIO_TEST_STYIO_BIN` to an installed compiler executable to exercise
Pafio through `pafio_project_workflow`. The test uses its own temporary
project and `PAFIO_HOME`. It checks selection, lock handling, invocation
isolation and Pafio’s JSON and compile plans. It does not read compiler
sources or validate compiler-generated files.
