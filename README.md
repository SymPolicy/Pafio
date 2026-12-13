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

`config.example.toml` lists the settings and their defaults. Copy it to
`$PAFIO_HOME/config.toml` (normally `~/.pafio/config.toml`) or select a file
with `PAFIO_CONFIG`. Only positive 32-bit unsigned integers are accepted.
Unknown fields, invalid TOML and files larger than 64 KiB invalidate the
entire configuration. Each command uses one immutable snapshot. A rejected
edit warns on stderr and retains the last valid snapshot in that process,
or defaults on first use. Removing the file restores defaults.

Connection setup is bounded. Connected transfers, builds and archive operations
have no elapsed-time cutoff. Credentials, project manifests and compiler
selection are not runtime settings.

For a non-dry-run publish, pass the full publish endpoint to `--registry`.
Pafio does not append a path. See the [client contract](docs/registry/Pafio-Registry-Client-Contract.md).

## Responsibilities

- Pafio: `pafio.toml`, `pafio.lock`, `.pafio/`, dependency and project workflows,
  metadata v1, vendor, pack, and publish client behavior.
- Styio: compile-plan consumption, compilation, diagnostics, receipts, runtime
  events, and compiler machine information.
- Consumers use Pafio's published metadata and workflow envelopes.

The completed trusted dependency kernel is an internal Pafio subsystem, not the
whole product boundary. Legacy names, commands, data, and protocol values are not
migrated or aliased.

## Developer entry

The implementation is native C++20/CMake. Start with
[docs/BUILD-AND-DEV-ENV.md](docs/BUILD-AND-DEV-ENV.md) and the
[CLI contract](docs/governance/Pafio-CLI-Contract.md); the active Better Plan
workspace is internal coordination state outside the published tree.
