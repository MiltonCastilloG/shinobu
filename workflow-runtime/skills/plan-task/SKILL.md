---
name: plan-task
description: "Create the task worktree and write current-task/spec.md (the contract) from a settled spec."
---

# Plan Task

Turn a settled spec into a worktree holding `current-task/spec.md`. Formats and rules: [task-format.md](task-format.md).

## Inputs

Workspace root, project, slug, build mode (`split` default, or `merged`), the task in the user's words, the spec Shinobu settled with the user, and on a re-spawn the user's answers.

## Procedure

1. **Worktree.** From the workspace root:
   - If `worktrees/<project>-<slug>` exists, reuse it. If `global-status.json` has no entry for it (an earlier attempt failed midway), register it with `python3 workflow-runtime/skills/start-task/scripts/register-global-status.py <workspace_root> <project> <slug> worktrees/<project>-<slug>`.
   - Otherwise run `workflow-runtime/skills/start-task/scripts/create-worktree.py` from the workspace root, with `--type` chosen as `start-task` describes; if the type is ambiguous, pick the closest instead of asking.
   - The script scaffolds a `current-task/status.json`; it's dead, ignore it except for one value: `Base:` in the header is `scope.base_branch` in it. On reuse without one, use the project's `git.default_branch` in `shinobu-workspace.yaml`.
2. **Resume.** If `current-task/log.md` ends with `plan: paused`, continue from the files with the answers. If its log already says `plan: done`, don't rewrite `spec.md`.
3. **Read the code** enough to know what each scenario changes and which existing tests use it. Read the project's own `CLAUDE.md` / `AGENTS.md` if present.
4. **Write `spec.md`** in the worktree's `current-task/`:
   - Header, with `Build:` set to the packed build mode.
   - Overview: the spec as packed, in a short paragraph or two, including what stays the same. Fill small gaps with defaults and say what you picked.
   - Scenarios as short Gherkin sentences (`- S1: Given … When … Then …`), with edge cases as rows under them, following "Writing scenarios" in [task-format.md](task-format.md). Everything the task adds or removes is in a scenario.
   - Under each scenario, a `Tests to update` row, or `none found`, from a search of every test and test helper, as "Tests to update" in [task-format.md](task-format.md) says.
   - Nothing about how to build it: no file names outside `Tests to update`, no implementation notes.
   Never edit project source or tests. Never run git commits or pushes.
5. **Reply,** ending with `Result:` and `- plan: done`. On a genuine product question you can't default, save what you have in `spec.md`, give `- plan: paused | questions` as the result, and end with `Questions:`. Shinobu keeps `log.md`; never write it.
