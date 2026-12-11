#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$#" -ne 1 ]]; then
  echo "usage: $0 <target-dir>" >&2
  exit 64
fi
TARGET="$1"

# The export is the reviewed tracked-file allowlist only. Untracked and
# ignored working-tree files (local credentials, caches, build output) must
# never reach a publication target just because they sit inside the checkout.
if ! git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "source is not a git work tree; refusing to export unreviewed files: $ROOT" >&2
  exit 1
fi

mkdir -p "$TARGET"
ROOT_REAL="$(cd "$ROOT" && pwd -P)"
TARGET_REAL="$(cd "$TARGET" && pwd -P)"
case "$TARGET_REAL" in
  "$ROOT_REAL"|"$ROOT_REAL"/*)
    echo "target must not be the source checkout or a directory inside it: $TARGET" >&2
    exit 1
    ;;
esac
# "/" needs an explicit guard: in the ancestor pattern "$TARGET_REAL"/* it would
# degenerate to //* and silently stop matching, letting the recursive wipe run
# against the filesystem root.
if [[ "$TARGET_REAL" == "/" ]]; then
  echo "target must not be the filesystem root: $TARGET" >&2
  exit 1
fi
case "$ROOT_REAL" in
  "$TARGET_REAL"/*)
    echo "target must not be an ancestor of the source checkout: $TARGET" >&2
    exit 1
    ;;
esac

TRACKED_LIST="$(mktemp)"
trap 'rm -f "$TRACKED_LIST"' EXIT
git -C "$ROOT" ls-files -z > "$TRACKED_LIST"

# Reject credential containers before anything is copied: a tracked secret
# file is a repository defect the export must not propagate.
credential_hit=0
while IFS= read -r -d '' path; do
  base="${path##*/}"
  reason=""
  case "$base" in
    .env|.env.*|*.pem|*.key|*.p12|credentials*|.npmrc|*.db)
      reason="credential container"
      ;;
  esac
  case "$path" in
    .ssh/*|*/.ssh/*|secrets/*|*/secrets/*)
      reason="credential container"
      ;;
  esac
  if [[ -n "$reason" ]]; then
    echo "refusing to export $reason: $path" >&2
    credential_hit=1
  fi
done < "$TRACKED_LIST"
if [[ "$credential_hit" -ne 0 ]]; then
  echo "export aborted: remove credential containers from tracked source" >&2
  exit 1
fi

# Mirror semantics from the previous rsync --delete export: the target must
# contain exactly the allowlisted tracked files afterwards. The destination's
# own Git metadata is preserved so exports can land inside a live repository
# checkout; tracked files never carry .git paths, so sparing it cannot leak
# unreviewed content into the mirror. The deletion runs from the destination
# itself so the -path exclusions are fixed literals: embedding the destination
# path in the pattern would let glob metacharacters in directory names (for
# example "target[backup]") misparse and stop sparing .git.
(
  cd "$TARGET_REAL"
  find . -mindepth 1 ! -path "./.git" ! -path "./.git/*" -delete
)

rsync -a --from0 --files-from="$TRACKED_LIST" "$ROOT"/ "$TARGET"/

echo "copied pafio tracked source to: $TARGET"
