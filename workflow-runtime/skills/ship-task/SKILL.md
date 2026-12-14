---
name: ship-task
description: "Run only by the sheep-ship subagent, after the user's `sync`; never from the main session. Ships an accepted task: archive, commit, merge base, test, push, integrate, close the worktree. Resumable."
disable-model-invocation: true
---

# Ship Task

Take a task from `review: pass` to merged and closed. The user's `sync` was the approval, so ask for no consent. Never force-push. Never destroy uncommitted work. Conflicts follow [conflict-resolution](../conflict-resolution/SKILL.md); every other git step is below.

## Inputs

Workspace root, worktree path, the `spec.md` and `log.md` paths, `run_all`, `check` when the project has it, and on a re-spawn the user's answers.

Read `spec.md` (its header gives the project, slug, base and source), `log.md`, and the project's own `CLAUDE.md` / `AGENTS.md` if present. Format: [task-format.md](../plan-task/task-format.md). The base checkout is the project's `path` in `shinobu-workspace.yaml`.

## Stopping and resuming

Leave the trees as they are, and end your reply with `Result:` and one of these. Never write `log.md`; Shinobu does.

- `- ship: paused | conflict`, then `Questions:` with each conflict and its options.
- `- ship: stopped | red: <test>`, with the failure under it, when tests fail after the merge.
- `- ship: stopped | base moved` or `- ship: stopped | base: <what>`, when the base checkout isn't safe to merge into (step 7).
- `- ship: stopped | git: <command>`, with git's message, for any other git failure.

**To resume,** go through the steps from the top and skip what git shows is already done. Special cases:

- A merge in progress in the worktree: skip steps 2–4, finish it as step 5 says, then go on to step 6.
- A merge in progress in the base checkout whose `MERGE_HEAD` is the feature tip: do pass two there, commit, push, then close. Any other merge in progress there is the user's: stop with `base: merge in progress`.
- If `origin/<feature>` already equals `HEAD` after step 5, the tests passed on it: go on to step 7.

## Steps

1. **Gate.** The last non-indented line of `log.md` must be `review: pass`, not counting `ship:` lines after it. Otherwise stop and say so, with no `Result:`.
2. **Archive.** In the worktree, copy `spec.md` and `log.md` to `docs/archive/<slug>/`. Cut the copied log after the last `review: pass` and its indented lines.
3. **Mark Done.** If `spec.md` has a `Source:` line, it names the file and the task row (`<file>: <row>`). Mark that row Done in the worktree's copy of the file, the way the file marks other rows. If it names no file, search the project's docs for the row; not found → skip and say so.
4. **Commit.** In the worktree, stop if the branch is `<base>`, `main` or `master`, or if the diff holds secrets. Stage every modified, deleted and untracked file of the task, the source file, and the archive (`git add -f` it if the project ignores it), all in one commit with a short technical message. Never `current-task/`.
5. **Merge the base.** `git fetch origin`, then `git merge origin/<base>`. On a conflict, do conflict-resolution's pass one and stop (`paused | conflict`). Re-spawned with the answers, do pass two and commit the merge.
6. **Test.** If `origin/<base>` was already an ancestor of `HEAD` before step 5 (the merge brought nothing), review's run stands: skip to 7. Otherwise `run_all` and `check` in the worktree. Re-run once a failure that looks like a flake. Still red → stop (`stopped | red: <test>`); don't push.
7. **Push and integrate.**
   - In the worktree: `git push -u origin HEAD`.
   - In the base checkout: it must be on `<base>` (else stop, `base: not on <base>`). `git fetch origin`. If `<base>` has commits `origin/<base>` lacks, stop (`base: unpushed commits`): they are the user's. Otherwise `git merge --ff-only origin/<base>`, then `git merge --no-ff <feature>`, then `git push origin <base>`.
   - That checkout is the user's own, and may hold their uncommitted work. Merge anyway; git refuses by itself if it would overwrite something. If it refuses, stop. Never stash, reset or clean there: their work is in it.
   - A conflict there is handled as in step 5, in that checkout.
   - If the push is rejected because `origin/<base>` moved, stop with `stopped | base moved`, and say that the local `<base>` holds an unpushed merge commit. Never rewrite it.
8. **Close.** Only once `origin/<base>` contains the feature branch.
   - In the worktree, `git status --porcelain` must show nothing but `current-task/`. Anything else is uncommitted work: stop (`git: uncommitted work in worktree`). Ignored files (builds, dependencies) are disposable.
   - `task_id` is the key of the `global-status.json` entry whose `worktree_path` is this worktree. If there is one, from the workspace root run `workflow-runtime/skills/close-scope/scripts/unregister-global-status.sh "<workspace_root>" "<task_id>"`.
   - Then `workflow-runtime/skills/close-scope/scripts/teardown-worktree.sh "<workspace_root>" "<worktree_path>" "<base checkout>"`. It removes the worktree, prunes, and deletes the local feature branch. Never delete the remote branch.
   - Then `bash scripts/generate-code-workspace.sh` from the workspace root. If it fails, warn; don't restore anything.

Then reply `ship: done | merged to <base>`. There is no log left to add it to: it's gone with the worktree.
