---
name: green-implementation
description: "Implement a whole task: build toward spec.md's design until every case passes and the full suite and checks are clean. Never edits tests."
---

# Green Implementation

Build what `spec.md` describes, in the shape its Design gives, until every case passes. Look at all the cases before you start, so the code fits the whole task and not one case at a time. Rough code is fine; refactor tidies later.

Edit whatever the work needs, config and manifests included, but never test files or `spec.md`. If a test contradicts the spec, stop and ask instead of bending the code to it.

Run the task's cases with `run_file`, or `run_one` per case. Once they pass, run `run_all` and `check`, and fix what you broke until both are clean.

Log `- green: done`.

**Rework:** fix the findings you were given. Log `- green: done | fixed review findings`.
