---
name: ship-task
description: "Ship an accepted task: archive, commit, merge base, test, push, integrate, close the worktree. Resumable, no consent prompts."
---

# Ship Task

Take a task from `review: pass` to merged and closed. The user's `sync` was the approval, so ask for no consent. Never force-push. Never destroy uncommitted work.

Several steps point at 1.0 skills. Use their git steps only. Where they speak of JSON, `status.json`, `open_questions`, `summary` or handoffs, use `spec.md`, `log.md` and short prose instead. Ignore their "only when explicitly invoked" and "resolve with the user" lines, except for conflicts.

## Inputs

Workspace root, worktree path, the `spec.md` and `log.md` paths, `run_all`, `check` when the project has it, and on a re-spawn the user's answers.

Read `spec.md` (its header gives the project, slug, base and source), `log.md`, and the project's own `CLAUDE.md` / `AGENTS.md` if present. Format: [task-format.md](../plan-task/task-format.md).

## Stopping and resuming

**To stop** after the gate (a conflict, red tests, or a git command that fails): append `- ship: paused | questions` to `log.md`, leave the trees as they are, and end your reply with `Questions:`.

**To resume,** go through the steps from the top and skip what git shows is already done. Two special cases:

- A merge in progress in the worktree comes right after the gate: finish it as step 5 says, then go back to step 2.
- If `origin/<feature>` already equals `HEAD` after step 5, the tests passed on it: go on to integrate.

## Steps

1. **Gate.** The last non-indented line of `log.md` must be `review: pass`, not counting `ship: paused` lines after it. Otherwise stop and say so, without logging.
2. **Archive.** In the worktree, copy `spec.md` and `log.md` to `docs/archive/<slug>/`. Cut the copied log after the last `review: pass` and its indented lines.
3. **Mark Done.** If `spec.md` has a `Source:` task row, mark that row Done in the worktree's copy of the file, the way the file marks other rows.
4. **Commit** as in [sync-task](../sync-task/SKILL.md) steps 2–3, in a single pass: every modified, deleted and untracked file of the task, the source file, and the archive (`git add -f` it if the project ignores it). Never `current-task/`.
5. **Merge the base.** `git fetch origin`, then merge `origin/<base>` into the feature branch. On a conflict, follow [conflict-resolution](../conflict-resolution/SKILL.md): pass one, then stop, with each conflict and its options under `Questions:`. Re-spawned with the answers, do pass two and commit the merge.
6. **Test.** `run_all` and `check` in the worktree. Re-run once a failure that looks like a flake. Still red → stop with the failure; don't push.
7. **Push and integrate.** Push the feature branch (`sync-task` step 5). Then follow [integrate-task](../integrate-task/SKILL.md) into `<base>`, in the checkout that has `<base>` checked out (normally the project's `path` in `shinobu-workspace.yaml`).
   - That checkout may hold the user's uncommitted work. Merge anyway; git refuses by itself if it would overwrite something. If it refuses, stop. Never stash, reset or clean there.
   - A conflict there is handled as in step 5, in that checkout.
   - If the push is rejected because `origin/<base>` moved, go back to step 5.
8. **Close.** Only once `origin/<base>` contains the feature branch. From the workspace root, follow [close-scope](../close-scope/SKILL.md) §2–4, with these changes:
   - The archive it requires is `spec.md` and `log.md` in `docs/archive/<slug>/`, with `<slug>` from `spec.md`'s header, not the folder name.
   - `repo_root` is the project's `path` in `shinobu-workspace.yaml`.
   - `task_id` is the key of the `global-status.json` entry whose `worktree_path` is this worktree. No such entry → skip the unregister.

Then reply `ship: done | merged to <base>`. Don't write that line to `log.md`: it's gone with the worktree.
