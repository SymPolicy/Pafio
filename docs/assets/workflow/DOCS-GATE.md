# Docs Gate

**Purpose:** Run Pafio runbook maintenance, documentation audit and local CLI contract checks together.

**Last updated:** 2026-12-14

## Command

Worktree docs gate:

```bash
./scripts/docs-gate.sh
```

Staged-only docs gate:

```bash
./scripts/docs-gate.sh --mode staged
```

Push or CI docs gate:

```bash
./scripts/docs-gate.sh --mode push --base origin/main
```

## What It Runs

1. `python3 scripts/team-docs-gate.py`
2. `python3 scripts/docs-audit.py`
3. `python3 scripts/cli-doc-gate.py`

`docs-audit.py` runs with `STYIO_SKIP_TEAM_DOC_GATE=1` when invoked through this entrypoint so the owner gate uses the requested change source exactly once.
The CLI check reads only Pafio documentation, including the endpoint and transport requirements.
