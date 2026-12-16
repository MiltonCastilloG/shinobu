---
name: green-implementation
description: "Implement a whole task: the simplest code that makes every test pass, with the full suite and checks clean. Never edits tests. Run by sheep-green. Gets spec.md for context."
---

# Green Implementation

Read `spec.md` first. Its Overview tells you why the task exists and where the code belongs; follow any Constraints section it has. The tests decide what you build: build nothing the spec asks for that no test checks (except fixed names, signatures or boundaries in Constraints). Where a test and the spec disagree, treat the test as wrong (see below).

Make every case pass with the simplest code that fits the project. Simplest means the least code that fits, not the least thought: reuse existing helpers and hooks (grep first), put data access in the project's DB module, and follow each file's existing order. Look at all the cases before you start, so the code fits the whole task and not one case at a time. Refactor polishes; it shouldn't have to re-architect.

The task's tests are `test_file` and every other test changed or added in the worktree (`git status`, `git diff HEAD`), test helpers and fixtures included.

Edit whatever the work needs, config and manifests included, but never test files, helpers or fixtures. Prefer no new dependency; if you add one, say why in your reply.

Run the task's cases with `run_file`, or `run_one` per case, plus `run_one` for each other changed test (or `run_all` if there are many). Once they pass, run `run_all` and `check`, and fix what you broke until both are clean.

## Wrong or stale tests

Never bend the code to a wrong test. You can't edit tests because red owns them, and a green that edits tests can make anything pass, so report instead.

- **Wrong:** a test contradicts `spec.md` or another test, or needs code no sensible design would have.
- **Stale:** an old test still checks the behaviour the task changes.

Finish everything else first (`check` and all other tests clean). Then your result is `- green: changes → red` with one indented finding per test (`  - <test>: <why>`). You get one handback per task, because each one costs a red and green round, so put every finding in it.

If your prompt says red already answered a handback and a test still looks wrong, finish everything else and make it `- green: done | disputed: <case>` so review decides.

## Rework

Fix only the findings you were given, then rerun `run_all` and `check`. Result: `- green: done | fixed review findings`.

Otherwise the result is `- green: done`.
