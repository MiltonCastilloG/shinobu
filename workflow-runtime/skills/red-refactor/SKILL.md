---
name: red-refactor
description: "Refactor pass 2: audit and tidy the tests in a task's diff without changing what they check."
---

# Red Refactor (pass 2: tests)

Audit and tidy the tests in the task's diff. Leave implementation alone in this pass.

## Contract

What is checked stays the same. Case names (`S1:`..`Sn:`), inputs, and assertions keep their meaning; keep every case active and at full strength. If an edit would alter what a test checks, leave that test as it was and log why. Tests must stand alone: keep them free of `current-task/` or Shinobu workspace imports and new dependencies.

## Test smell checklist

Check every item below across the test diff and account for each in your Smell Audit (`Checked` / `Fixed` / `Skipped: <reason>`):

1. **Real-time waits:** `sleep(...)` or `setTimeout(...)` waits in the test diff. Replace with deterministic `waitFor`, event, or fake-timer helpers when assertions stay identical and green.
2. **Monolithic test file / repeated setup:** a new test file > 350 LOC or duplicated setup across ≥ 3 `describe`/`it` blocks. Extract local fixture/factory helpers or split by logical group while preserving exact `S1:`..`Sn:` names and assertions.
3. **Dead mocks & unused helpers:** unused mocks, fixtures, or helpers left behind after handbacks. Remove them.

Apply one cleanup at a time, verifying with `run_file` (or `run_all`) and `check`; if a cleanup breaks tests twice, revert it by hand and log `Skipped (broke tests)`.

Finish with `run_all` and `check` passing. If every item is genuinely clean, make no edits.
