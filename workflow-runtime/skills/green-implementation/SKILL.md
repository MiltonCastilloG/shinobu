---
name: green-implementation
description: "Implement a whole task: build toward spec.md's design until every case passes and the full suite and checks are clean. Never edits tests."
---

# Green Implementation

Build what `spec.md` describes, in the shape its Design gives, until every case passes. Look at all the cases before you start, so the code fits the whole task and not one case at a time. Rough code is fine; refactor tidies later.

Edit whatever the work needs, config and manifests included, but never test files or `spec.md`. Never bend the code to a wrong test.

Run the task's cases with `run_file`, or `run_one` per case. Once they pass, run `run_all` and `check`, and fix what you broke until both are clean.

**Wrong or stale tests:** when a task test contradicts `spec.md`, or an old test still checks what this task changes, finish everything else (`check` and all other tests clean), then log `- green: changes → red` with one indented finding per test (`  - <test>: <why>`). This happens once per task. If your prompt says red already answered a handback and a test still looks wrong, finish everything else and log `- green: done | disputed: <case>` so review decides.

Otherwise log `- green: done` (or `- green: done | fixed review findings` in review rework).
