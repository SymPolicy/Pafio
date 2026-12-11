#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Resolve the real hooks directory: in a linked worktree .git is a file, so
# the shared common dir holds hooks instead. rev-parse may print a relative
# result (".git" in a main worktree); it is relative to $ROOT because of -C,
# so anchor it there instead of the caller's working directory.
COMMON_DIR="$(git -C "$ROOT" rev-parse --git-common-dir 2>/dev/null || true)"
if [[ -n "$COMMON_DIR" && "$COMMON_DIR" != /* ]]; then
  COMMON_DIR="$ROOT/$COMMON_DIR"
fi
HOOKS_DIR="${COMMON_DIR:-$ROOT/.git}/hooks"
PRE_PUSH="$HOOKS_DIR/pre-push"
PRESERVED="$HOOKS_DIR/pre-push.preserved"

if [[ ! -d "$HOOKS_DIR" ]]; then
  echo "missing git hooks directory for: $ROOT" >&2
  exit 1
fi

# Never overwrite an existing foreign pre-push control: move it aside and
# chain it ahead of the submit gate so the previously installed check still
# runs. Re-running the installer refreshes the chain without re-moving it.
if [[ -e "$PRE_PUSH" ]] && ! grep -q 'submit-gate.py --profile pre-push' "$PRE_PUSH" 2>/dev/null; then
  if [[ -e "$PRESERVED" ]]; then
    echo "cannot preserve existing hook: $PRESERVED already exists" >&2
    exit 1
  fi
  mv "$PRE_PUSH" "$PRESERVED"
  echo "preserved existing pre-push hook at: $PRESERVED"
fi

cat >"$PRE_PUSH" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
PRESERVED="$(git rev-parse --git-common-dir)/hooks/pre-push.preserved"
if [[ -x "$PRESERVED" ]]; then
  "$PRESERVED" "$@"
fi
python3 scripts/submit-gate.py --profile pre-push
EOF

chmod +x "$PRE_PUSH"
echo "installed git pre-push hook: $PRE_PUSH"
