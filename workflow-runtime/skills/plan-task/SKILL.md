---
name: plan-task
description: "Create the task worktree, write current-task/spec.md (the contract), and write and prove the task's failing tests directly."
---

# Plan Task

Turn a settled spec into a worktree holding `current-task/spec.md` and the task's failing tests. Formats and rules: [task-format.md](task-format.md).

## Inputs

Workspace root, project, slug, the task in the user's words, the spec Shinobu settled with the user, the test commands (`run_all`, `run_one`, `test_file`, and maybe `run_file` and `check`), and on a re-spawn the user's answers.

## Procedure

1. **Worktree.** From the workspace root:
   - If `worktrees/<project>-<slug>` exists, reuse it. If `global-status.json` has no entry for it (an earlier attempt failed midway), register it with `python3 workflow-runtime/skills/start-task/scripts/register-global-status.py <workspace_root> <project> <slug> worktrees/<project>-<slug>`.
   - Otherwise run `workflow-runtime/skills/start-task/scripts/create-worktree.py` from the workspace root, with `--type` chosen as `start-task` describes; if the type is ambiguous, pick the closest instead of asking.
   - The script scaffolds a `current-task/status.json`; it's dead, ignore it except for one value: `Base:` in the header is `scope.base_branch` in it. On reuse without one, use the project's `git.default_branch` in `shinobu-workspace.yaml`.
2. **Resume.** If `current-task/log.md` ends with `plan: paused`, continue from the files with the answers. If its log already says `plan: done`, don't rewrite `spec.md`.
3. **Read the code** enough to know what the task changes and which existing tests use it. Read the project's own `CLAUDE.md` / `AGENTS.md` if present.
4. **Write `spec.md`** in the worktree's `current-task/`:
   - Header (`Project`, `Slug`, `Base`, and `Source` if the user named one).
   - `## Overview`: the full settled spec as packed — every requirement, exact user-visible values (messages, status codes, addresses, timings), what stays the same, and any defaults you picked.
   - `## Constraints` *(only when the settled spec fixes them)*: preserve any module paths, exported names, signatures, or error-handling boundaries fixed by the user's settled spec so `green` sees them. Don't invent implementation notes or file names the user didn't fix.
   - No `## Scenarios`, no `Tests to update` — the failing tests *are* the scenarios. If you hit a genuine product question you can't default, save `spec.md`, give `- plan: paused | questions` as the result, and end with `Questions:` before writing any tests.
5. **Write and prove tests.** Follow [build-rules.md](../../rules/build-rules.md) and [red-implementation/SKILL.md](../red-implementation/SKILL.md) in the same pass: write the task's scenarios into the task's test file(s), update every broken old test in the worktree, prove every case fails on its own assertion (or already passes), and run `check`. Never edit implementation source. Never run git commits or pushes.
6. **Reply,** ending with `Result:` and `- plan: done | <n> cases, <k> already passing`. On a genuine product question you can't default, save what you have in `spec.md`, give `- plan: paused | questions` as the result, and end with `Questions:`. Shinobu keeps `log.md`; never write it.
