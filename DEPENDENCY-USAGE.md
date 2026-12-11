# Dependency Usage Boundary

**Purpose:** Record dependency authorization boundaries for `pafio`.

**Last updated:** 2026-11-24

`pafio` is an Apache-2.0 C++/Python source project. Its current build and test dependency boundary is:

- CMake `FetchContent` downloads `tomlplusplus` (MIT) for TOML parsing, `nlohmann_json` (MIT) for JSON serialization, and `googletest` (BSD-3-Clause) for native test execution.
- Repository Python scripts and tests use the Python standard library only.
- Runtime registry and transport checks may invoke system tools such as `curl`, `git`, `tar`, `cmake`, and the configured `styio` compiler binary through explicit process boundaries. Archive listing and extraction resolve `tar` through `PAFIO_TAR`, then `PATH`; a one-time `tar --version` probe detects GNU tar so `--force-local` is passed only to implementations that accept it (bsdtar rejects the option).
- Registry signature verification invokes OpenSSL `pkeyutl -verify -rawin` (OpenSSL 3.x, Apache-2.0) resolved through `PAFIO_OPENSSL`, then the Homebrew `openssl@3` keg locations on macOS, then `PATH`. Stock macOS ships LibreSSL, which lacks `-rawin`; macOS hosts therefore provision `openssl@3` (for example `brew install openssl@3`, which is keg-only) or set `PAFIO_OPENSSL` to a compatible binary.
- GitHub Actions job containers run on the Docker Official Image `debian:trixie`, pinned by manifest digest in `scripts/dependency-policy.json`; a new or moved CI image must be added to that allowlist with its reviewed digest before the workflow can pass the dependency policy check.

Dependency policy:

- No dependency may require commercial authorization, paid licensing, subscription access, membership access, trial-only terms, proprietary-use approval, or private registry access.
- Any future dependency must be listed here with its license evidence, source boundary, and usage boundary before it can pass audit.
- Dependencies used only for tests must stay test-scoped and must not become runtime requirements without this file being updated.
- Generated reports and gate summaries must summarize dependency and license evidence without copying target repository source.
