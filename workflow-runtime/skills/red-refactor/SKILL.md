---
name: red-refactor
description: "Refactor pass 2: tidy the tests in a task's diff without changing what they check."
---

# Red Refactor (pass 2: tests)

Clean up the tests in the task's diff: shared helpers and fixtures, naming, file layout. Leave implementation alone in this pass.

What is checked stays the same. Case names, inputs and assertions keep their meaning, and no case is dropped, skipped or weakened. If a change would alter what a test checks, stop and leave that test as it was. Tests must still stand alone: no import or read of `current-task/` or the Shinobu workspace, and no new dependency.

Finish with `run_all` and `check` passing. If one of your edits breaks something, fix or undo it by hand.
