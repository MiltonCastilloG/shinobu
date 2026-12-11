---
name: green-implementation
description: "Implement a whole task: the simplest code that makes every test pass, with the full suite and checks clean. Never edits tests."
---

# Green Implementation

The tests are the source of truth. Make every case pass with the simplest code that fits the project, and build nothing the cases don't need. Look at all the cases before you start, so the code fits the whole task and not one case at a time. Rough code is fine; refactor tidies later.

The task's tests are `test_file` and every other test changed or added in the worktree (`git status`, `git diff HEAD`).

Edit whatever the work needs, config and manifests included, but never test files.

Run the task's cases with `run_file`, or `run_one` per case. Once they pass, run `run_all` and `check`, and fix what you broke until both are clean.

**Wrong or stale tests:** never bend the code to a wrong test. When a task test contradicts another test or can't pass with sensible code, or an old test still checks what the task's tests change, finish everything else (`check` and all other tests clean), then your result is `- green: changes → red` with one indented finding per test (`  - <test>: <why>`). This happens once per task. If your prompt says red already answered a handback and a test still looks wrong, finish everything else and make it `- green: done | disputed: <case>` so review decides.

Otherwise the result is `- green: done` (or `- green: done | fixed review findings` in review rework).
