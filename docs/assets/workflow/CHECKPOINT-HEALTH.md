# Checkpoint Health

**Purpose:** Define the repository-wide build/test health entrypoint for `pafio` so CI and checkpoint delivery can call one script instead of wiring native checks inline.

**Last updated:** 2026-12-14

## Command

Default checkpoint health:

```bash
./scripts/checkpoint-health.sh
```

## What It Runs

1. `native-check.sh`
2. `extractability-check.sh`

The health entrypoint runs the repository's native and extractability checks.
