---
name: close-scope
description: "Close path resolution, global-status unregister, worktree teardown. close-task only — after integrate."
disable-model-invocation: true
---

# Close Scope

Paths + registry teardown + worktree delete. Run **after** integrate (archive already on `main`).

## 1. Resolve paths

| Input | Req |
|-------|-----|
| Worktree path | yes |

Missing → return the question in `open_questions` and stop.

1. Path → absolute. Dir exist?
2. `slug` = final folder name.
3. `workspace_root` — dir with `global-status.json`.
4. `repo_root` — the git root of the repo that owns the worktree: the task's `project` entry `path` in `shinobu-workspace.yaml`, resolved against `workspace_root` (`.` for shinobu self-tasks, `projects/<project>` for managed projects). Missing or ambiguous → return the question and stop.
5. `archive_dir` = `docs/archive/<slug>/` under `repo_root`.

## 2. Unregister

**Only close-scope unregister** mutates `global-status.json`. Schema: [global-status-format.md](../current-task-update/global-status-format.md).

Prereq: `docs/archive/<slug>/report.json`, `report.md`, and `scenarios.json` exist.

```bash
workflow-runtime/skills/close-scope/scripts/unregister-global-status.sh "<workspace_root>" "<task_id>"
```

`task_id` from status or registry. No file → script skips (exit 0).

## 3. Teardown

Prereq: integrate done + unregister done (or skip). No confirm needed.

Capture the task branch from `git worktree list` **before** delete (needed when the folder is already gone but registration is `prunable`).

```bash
workflow-runtime/skills/close-scope/scripts/teardown-worktree.sh "<workspace_root>" "<worktree_path>" "<repo_root>"
```

Script steps, all in `repo_root` (a managed project's worktree is registered in that project's repo, not the workspace's):

1. `rm -rf` the worktree path (skip if already missing)
2. `git worktree prune`
3. `git branch -D <branch>` when the branch is not checked out in any remaining worktree

Do **not** delete remote branches or run `git push origin --delete` — operator may push `main` only.

Whole worktree gone — not only `current-task/`.

## 4. Regenerate workspace

From `workspace_root` after teardown:

```bash
bash scripts/generate-code-workspace.sh
```

Regen failure: warn the operator; do not restore the deleted worktree.

## Never delete

`docs/archive/`, repo workflow docs, other worktrees.

## Report

Archive paths, unregister result, worktree removed, branch deleted (if any), prune result, suggestion count.
