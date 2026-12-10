---
name: plan-task
description: "Create the task worktree and write current-task/spec.md (the contract) and log.md (the record) from a settled spec."
---

# Plan Task

Turn a settled spec into a worktree holding `current-task/spec.md` and `current-task/log.md`. Formats and rules: [task-format.md](task-format.md).

## Inputs

Workspace root, project, slug, build mode (`split` default, or `merged`), the task in the user's words, the spec Shinobu settled with the user, and on a re-spawn the user's answers.

## Procedure

1. **Worktree.** From the workspace root:
   - If `worktrees/<project>-<slug>` exists, reuse it. If `global-status.json` has no entry for it (an earlier attempt failed midway), register it with `python3 workflow-runtime/skills/start-task/scripts/register-global-status.py <workspace_root> <project> <slug> worktrees/<project>-<slug>`.
   - Otherwise run `workflow-runtime/skills/start-task/scripts/create-worktree.py` from the workspace root, with `--type` chosen as `start-task` describes; if the type is ambiguous, pick the closest instead of asking.
   - The script scaffolds a `current-task/status.json`; it's dead, ignore it except for one value: `Base:` in the header is `scope.base_branch` in it. On reuse without one, use the project's `git.default_branch` in `shinobu-workspace.yaml`.
2. **Resume.** If `current-task/log.md` ends with `plan: paused`, continue from the files with the answers. If its log already says `plan: done`, don't rewrite `spec.md`.
3. **Read the code** enough to name real modules, entry points, callers and existing tests. Read the project's own `CLAUDE.md` / `AGENTS.md` if present.
4. **Write `spec.md`** in the worktree's `current-task/`:
   - Header, with `Build:` set to the packed build mode.
   - The spec as packed. Fill small gaps with defaults and say what you picked.
   - Scenarios as one-sentence Gherkin lines tagged with requirement ids (`- S1 (R1, R2): Given … When … Then … And … But …`), following "Writing scenarios" in [task-format.md](task-format.md). Every requirement is in a scenario, or Design names the existing test that covers it.
   - Design notes.
   Never edit project source or tests. Never run git commits or pushes.
5. **Log.** Append `- plan: done` to `log.md`, creating the file if needed. On a genuine product question you can't default, save what you have in `spec.md`, append `- plan: paused | questions`, and end your reply with `Questions:`.
