#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: scripts/delivery-gate.sh [options]

Run the Pafio delivery floor by composing repository hygiene, the docs
gate, the repository-local secret scan, and checkpoint health into one entrypoint.

Options:
  --mode <auto|checkpoint|staged|push>
                            Delivery mode (default: auto)
  --base <ref>              Base ref for team-docs-gate branch checks
  --range <rev-range>       Explicit revision range for repo-hygiene push mode
  --skip-health             Skip checkpoint-health (docs/process-only deliveries)
  --skip-audit              Skip the repository-local secret scan
  --build-dir <dir>         Forwarded to checkpoint-health
  -h, --help                Show this help
USAGE
}

log() {
  echo "[delivery-gate] $*"
}

run_cmd() {
  log "$*"
  "$@"
}

default_upstream_base() {
  git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null || true
}

has_worktree_changes() {
  [[ -n "$(git status --porcelain=v1 --untracked-files=all)" ]]
}

resolve_delivery_base() {
  local configured upstream_branch
  configured="${BASE_REF:-${STYIO_DELIVERY_BASE:-${STYIO_TEAM_DOC_GATE_BASE:-}}}"
  if [[ -n "$configured" ]]; then
    echo "$configured"
    return 0
  fi

  upstream_branch="$(default_upstream_base)"
  if [[ -n "$upstream_branch" ]]; then
    echo "$upstream_branch"
    return 0
  fi
  return 1
}

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

MODE="auto"
BASE_REF=""
REV_RANGE=""
RUN_HEALTH=1
RUN_AUDIT=1
BUILD_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      MODE="$2"
      shift 2
      ;;
    --base)
      BASE_REF="$2"
      shift 2
      ;;
    --range)
      REV_RANGE="$2"
      shift 2
      ;;
    --skip-health)
      RUN_HEALTH=0
      shift
      ;;
    --skip-audit)
      RUN_AUDIT=0
      shift
      ;;
    --build-dir)
      BUILD_DIR="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

REPO_CMD=(python3 scripts/repo-hygiene-gate.py)
DOCS_GATE_CMD=(./scripts/docs-gate.sh)
AUDIT_CMD=(python3 scripts/secret-scan.py)
HEALTH_CMD=(./scripts/checkpoint-health.sh)

EXPLICIT_RANGE="$REV_RANGE"
if [[ "$MODE" == auto || "$MODE" == push ]]; then
  BASE_REF="$(resolve_delivery_base || true)"
  if [[ -z "$BASE_REF" ]]; then
    echo "$MODE mode requires --base <ref> or a configured local tracking ref" >&2
    exit 2
  fi
  if [[ "$BASE_REF" == -* ]] || ! git rev-parse --verify --quiet --end-of-options "$BASE_REF^{commit}" >/dev/null; then
    echo "delivery base is not a local commit: $BASE_REF" >&2
    exit 2
  fi
  REV_RANGE="${REV_RANGE:-${BASE_REF}..HEAD}"
  if [[ "$REV_RANGE" == -* ]] || ! COUNT="$(git rev-list --count "$REV_RANGE" --)"; then
    echo "invalid delivery range: $REV_RANGE" >&2
    exit 2
  fi
  if [[ "$COUNT" -eq 0 ]] && ! git merge-base --is-ancestor HEAD "$BASE_REF"; then
    echo "empty delivery range excludes local commits" >&2
    exit 2
  fi
fi
if [[ -n "$BUILD_DIR" ]]; then
  HEALTH_CMD+=(--build-dir "$BUILD_DIR")
fi

case "$MODE" in
  auto)
    if has_worktree_changes; then
      run_cmd python3 scripts/repo-hygiene-gate.py --mode worktree
      run_cmd ./scripts/docs-gate.sh --mode worktree
    else
      log "worktree: nothing to check"
    fi

    if [[ "$COUNT" -gt 0 ]]; then
      run_cmd python3 scripts/repo-hygiene-gate.py --mode push --range "$REV_RANGE"
      run_cmd ./scripts/docs-gate.sh --mode push --base "$BASE_REF"
    else
      log "push range ${BASE_REF}..HEAD: nothing to check"
    fi
    ;;
  checkpoint)
    REPO_CMD+=(--mode worktree)
    DOCS_GATE_CMD+=(--mode worktree)
    run_cmd "${REPO_CMD[@]}"
    run_cmd "${DOCS_GATE_CMD[@]}"
    ;;
  staged)
    REPO_CMD+=(--mode staged)
    DOCS_GATE_CMD+=(--mode staged)
    run_cmd "${REPO_CMD[@]}"
    run_cmd "${DOCS_GATE_CMD[@]}"
    ;;
  push)
    REPO_CMD+=(--mode push)
    REPO_CMD+=(--range "$REV_RANGE")
    DOCS_GATE_CMD+=(--mode push --base "$BASE_REF")
    run_cmd "${REPO_CMD[@]}"
    run_cmd "${DOCS_GATE_CMD[@]}"
    ;;
  *)
    echo "Unsupported mode: $MODE" >&2
    usage >&2
    exit 2
    ;;
esac

if [[ "$RUN_AUDIT" -eq 1 ]]; then
  if [[ -n "$REV_RANGE" ]]; then
    run_cmd "${AUDIT_CMD[@]}" --range "$REV_RANGE"
  fi
  if [[ -z "$EXPLICIT_RANGE" || "$MODE" == auto ]]; then
    run_cmd "${AUDIT_CMD[@]}"
  fi
else
  log "secret-scan skipped"
fi

if [[ "$RUN_HEALTH" -eq 1 ]]; then
  run_cmd "${HEALTH_CMD[@]}"
else
  log "checkpoint-health skipped"
fi

log "all checks passed"
