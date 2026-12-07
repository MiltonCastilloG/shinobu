---
name: cancel-task
description: "Destructively cancel an ongoing task: delete its remote and local branch, worktree, and registry entry. No archive, no record. Black sheep; parent-only."
---

# Cancel Task

Throw an ongoing task away. Nothing is archived or recorded: the task's remote branch, local branch, worktree, and `global-status.json` entry are deleted, and that is all. One script does it. Never `rm`, `git`, or edit `global-status.json` by hand.

Close is the opposite path: it archives, integrates, and then tears down. Cancel never requires or writes archive files.

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Task ref | Yes | `<project>:<n>` (the `global-status.json` key) or `<project>/<slug>` |

A missing ref → return the question in `open_questions` and stop.

## Run

From the workspace root:

```bash
python3 workflow-runtime/skills/cancel-task/scripts/cancel-task.py --task <ref>
```

Steps, in order:

1. **Resolve** the task in `global-status.json`, the project's path and remote in `shinobu-workspace.yaml`, and the branch from the owning repo's worktree list.
2. **Remote** — delete the branch on the remote when it exists there.
3. **Teardown** — `close-scope/scripts/teardown-worktree.sh` with the project's git root: remove the folder, prune, delete the local branch.
4. **Unregister** — `close-scope/scripts/unregister-global-status.sh`. If `active_task` pointed at this task it moves to the next one.
5. **Regen** `shinobu.code-workspace`.

Each step skips when its target is already gone. A failed step stops the run; the registry entry goes last, so running the same command again finishes the job.

The script refuses, deleting nothing, when the worktree is not under `worktrees/` or the branch is the project's default branch. It never touches `docs/archive/`, the default branch, or other worktrees.

## Results

| `status` | Exit | Do |
|----------|------|----|
| `ok` | 0 | Report what was deleted |
| `question` | 2 | A worktree folder exists with no matching task. Return `question` in `open_questions`; nothing was deleted |
| `error` | 1 | Return `errors` in `open_questions`, with `steps` so the user sees how far it got. Re-running after a fix resumes |

## Return

```json
{
  "open_questions": [],
  "summary": "Cancelled castlemill-landing:1 (coming-soon-home-link): deleted origin/feature/coming-soon-home-link, worktree worktrees/castlemill-landing-coming-soon-home-link, local branch, registry entry."
}
```
