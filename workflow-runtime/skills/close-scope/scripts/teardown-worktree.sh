#!/usr/bin/env bash
# Remove task worktree, prune git registration, delete local feature branch.
# Only sheep-close (via close-scope §3) and black-sheep-cancel-worktree (via
# cancel-task) should call this.
# Usage: teardown-worktree.sh <workspace_root> <worktree_path> [git_root]
#
# git_root is the repo that owns the worktree (projects/<project> for a managed
# project, the workspace itself for shinobu tasks). When omitted it is taken from
# the worktree folder; if that is gone too, the workspace root is used.
set -euo pipefail

ROOT="${1:?workspace root}"
WT_INPUT="${2:?worktree path}"
GIT_ROOT_INPUT="${3:-}"

# Absolute, symlink-resolved path; the path need not exist (the folder may be gone).
real_path() {
  python3 -c 'import os, sys; print(os.path.realpath(os.path.join(sys.argv[1], sys.argv[2])))' "$ROOT" "$1"
}

WT_ABS="$(real_path "$WT_INPUT")"

GIT_ROOT=""
if [[ -n "$GIT_ROOT_INPUT" ]]; then
  GIT_ROOT="$(git -C "$(real_path "$GIT_ROOT_INPUT")" rev-parse --show-toplevel)"
elif [[ -d "$WT_ABS" ]] && COMMON="$(git -C "$WT_ABS" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)"; then
  GIT_ROOT="$(git -C "$(dirname "$COMMON")" rev-parse --show-toplevel)"
elif git -C "$ROOT" rev-parse --git-dir >/dev/null 2>&1; then
  GIT_ROOT="$(git -C "$ROOT" rev-parse --show-toplevel)"
fi

# Capture the branch before deleting: a missing folder still lists as prunable.
BRANCH=""
if [[ -n "$GIT_ROOT" ]]; then
  while IFS= read -r line; do
    case "$line" in
      "worktree "*) path="$(real_path "${line#worktree }")" ;;
      "branch refs/heads/"*)
        if [[ "$path" == "$WT_ABS" ]]; then
          BRANCH="${line#branch refs/heads/}"
          break
        fi
        ;;
    esac
  done < <(git -C "$GIT_ROOT" worktree list --porcelain)
fi

if [[ -d "$WT_ABS" ]]; then
  rm -rf -- "$WT_ABS"
  echo "removed: $WT_ABS"
else
  echo "skip: worktree path missing ($WT_ABS)"
fi

if [[ -z "$GIT_ROOT" ]]; then
  echo "warn: no git root; skipped prune and branch delete" >&2
  exit 0
fi

git -C "$GIT_ROOT" worktree prune
echo "pruned: worktree registrations in $GIT_ROOT"

if [[ -n "$BRANCH" ]]; then
  if git -C "$GIT_ROOT" worktree list --porcelain | grep -qx "branch refs/heads/${BRANCH}"; then
    echo "skip branch delete: ${BRANCH} still checked out in another worktree"
  elif git -C "$GIT_ROOT" show-ref --verify --quiet "refs/heads/${BRANCH}"; then
    git -C "$GIT_ROOT" branch -D "$BRANCH"
    echo "deleted branch: ${BRANCH}"
  else
    echo "skip branch delete: ${BRANCH} not found locally"
  fi
else
  echo "skip branch delete: no branch registered for $WT_ABS in $GIT_ROOT"
fi
