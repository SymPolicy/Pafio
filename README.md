# Pafio

**Purpose:** Define Pafio as the Styio ecosystem's package manager and local project workflow entry.

**Last updated:** 2026-07-30

Pafio is the Cargo/CMake-style terminal entry for Styio projects. It owns project
creation, manifests, dependency resolution, deterministic lock and vendor state,
build orchestration, project metadata, packaging, and publishing.

```text
pafio new|init|doctor|metadata|add|remove|sync|tree
pafio check|build|run|test
pafio vendor|pack|publish
pafio registry trust
pafio machine-info
```

`check`, `build`, `run`, and `test` synchronize dependencies before using the
externally installed `styio` compiler. Compiler discovery is
`--styio-bin` → `PAFIO_STYIO_BIN` → `styio` on `PATH`. Pafio never installs,
updates, switches, pins, builds, or caches Styio.

Pafio remains useful offline when the selected lock and required sources are
already available. `--locked` forbids lock mutation, `--offline` forbids network
access, and `--frozen` enables both restrictions.

## Runtime configuration

`config.example.toml` lists the supported operational settings and defaults.
Copy it to `$PAFIO_HOME/config.toml` (normally `~/.pafio/config.toml`) or select
another file using `PAFIO_CONFIG`. Without `PAFIO_HOME`, Windows uses `HOME`,
then `USERPROFILE`, then `HOMEDRIVE` plus `HOMEPATH` for `~`.
Values are positive 32-bit unsigned integers.
Unknown fields, invalid TOML and files over 64 KiB are rejected as a whole.
Each command takes one immutable snapshot; a malformed edit warns on stderr
and retains the last valid snapshot for that file (defaults on first use).
Removing the file restores defaults. Connection establishment is bounded;
connected transfers, builds and archive operations have no elapsed-time cutoff.
Credentials, project manifests and compiler selection are not runtime settings.

## Ownership

- Pafio: `pafio.toml`, `pafio.lock`, `.pafio/`, dependency and project workflows,
  metadata v1, vendor, pack, and publish client behavior.
- Styio: compile-plan consumption, compilation, diagnostics, receipts, runtime
  events, and compiler machine information.
- Pafio’s published metadata and workflow envelopes are the interfaces for external consumers.

The completed trusted dependency kernel is an internal Pafio subsystem, not the
whole product boundary. Legacy names, commands, data, and protocol values are not
migrated or aliased.

## Developer entry

The implementation is native C++20/CMake. Start with
[docs/BUILD-AND-DEV-ENV.md](docs/BUILD-AND-DEV-ENV.md) and the
[CLI contract](docs/governance/Pafio-CLI-Contract.md); the active Better Plan
workspace is internal coordination state outside the published tree.
