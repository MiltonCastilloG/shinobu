---
name: red-refactor
description: "Refactor pass 2: audit and tidy the tests in a task's diff — splitting mega-tests and mixed harnesses, removing TDD scaffolding, and cleaning fixture churn — without weakening what they check."
---

# Red Refactor (pass 2: tests)

Audit and tidy the tests in the task's diff. Leave implementation alone in this pass.

Red-phase tests are written fast before the implementation exists, so they routinely accumulate single-file sprawl, mega-`it()` blocks, mixed harnesses, and dynamic-import workarounds. Your job is to turn them into clean, idiomatic tests that fail in isolation and read like the rest of the repo — without weakening coverage.

## Scope

Inspect every test file and test helper touched by the task diff (`git diff $(git merge-base origin/<base branch> HEAD)` plus untracked files via `git ls-files --others --exclude-standard`, ignoring `current-task/`), including shared fixtures and existing test files that were edited.

## Contract & allowed refactorings

Every requirement, input, and assertion keeps its meaning and stays active at full strength. Tests must stand alone (no `current-task/` or Shinobu workspace imports, no new dependencies).

Within that contract, these structural refactorings are explicitly allowed and expected when triggered by the checklist:
- **Split a mega-`it()` into a `describe` block:** turn a long `it("S1: ...")` into `describe("S1: ...", () => { beforeEach(...); it("...", ...); it("...", ...); })`. Keeping the `S<n>:` prefix on the `describe` preserves `run_one` selection and review traceability.
- **Split a large or mixed-harness test file:** break it into sibling test files under the task's test directory (e.g. `*.backend.test.ts`, `*.ui.test.tsx`), and move helpers shared by ≥ 2 files into a local non-test helper module (e.g. `helpers.ts`). Keep file-specific `vi.mock` calls in the file whose harness needs them.
- **Replace TDD lazy imports with static imports** once the target modules exist.
- **Restore shared fixture defaults** and pass per-test overrides instead.

## Test smell checklist

Check every item across the full test scope and account for each in your Smell Audit (`Checked` / `Fixed` / `Skipped: <reason>`):

1. **Mega-tests & mid-test resets:** any `it()`/`test()` > ~60 LOC, chaining sub-scenario helpers (e.g. `await s1Invalid...()`), or manually calling `cleanup()`, `reset*()`, or `DELETE FROM` mid-test. Split into `describe("S<n>: ...", ...)` with `beforeEach`/`afterEach` and focused `it()` blocks so each sub-case runs in isolation.
2. **Monolithic or mixed-harness file:** a new test file > 350 LOC, or one file mixing distinct harnesses (e.g. backend HTTP/DB and UI rendering/mocked API). Split by harness or feature area into sibling test files under the task's test directory; extract shared setup into a local helper module if ≥ 2 files need it.
3. **Leftover TDD scaffolding & dead test code:** `import.meta.glob` or mid-test `await import(...)` left over from before production modules existed, or unused mocks, fixtures, and helpers left behind after handbacks. Convert lazy imports to static imports and delete dead code.
4. **Real-time waits:** `sleep(...)` or `setTimeout(...)` waits in the test diff. Replace with deterministic `waitFor`, event, or fake-timer helpers.
5. **Shared-fixture & existing-test hygiene:** changes to shared fixture defaults (e.g. `test/fakeApi.ts`) made only for one test's case, or unrelated rewrites of existing passing tests. Restore the shared default and pass per-test overrides; revert unrequested churn in existing test files.

## Guardrails

- **One smell per edit-and-verify step:** apply one cleanup at a time, then verify with `run_file` (or `run_all` when splitting/adding files) and `check`. If an edit breaks tests twice, revert it by hand and log `Skipped (broke tests): <error>`.
- **High bar for `Skipped`:** because the test runner verifies every step immediately, hypothetical risk is not a reason to skip. Do not skip because setup already has local helpers, because helpers or `vi.mock` would need to move, because a prompt named one `test_file`, or out of fear of `S1:`..`Sn:` names. Only log `Skipped` after a verified failure (two failed attempts) or a concrete runner constraint you directly observed.

Finish with `run_all` and `check` passing. If every item is genuinely clean, make no edits.
