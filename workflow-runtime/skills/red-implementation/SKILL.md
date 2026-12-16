---
name: red-implementation
description: "Write the tests for a whole task: one lean functional case per user flow, each failing for the right reason. Never touches implementation. Used by sheep-plan (initial pass) and sheep-red (rework) on a task worktree with current-task/spec.md. Not for writing tests outside a Shinobu task."
---

# Red Implementation

Read all of `spec.md` first (format: [task-format.md](../plan-task/task-format.md)). Write the task's scenarios into the task's test file(s) and prove each case fails for the right reason. Never touch implementation.

Keep it lean: the shortest tests that would fail if the behaviour were wrong. Rough is fine; refactor tidies later.

## Write the cases

- **Group by scenario, isolate by `it()`.** Follow "Writing scenarios" in [task-format.md](../plan-task/task-format.md) (3–6 scenarios usual, rarely > 8). Drive each flow from outside (a page, request, or command). Keep a simple flow as one `it("S1: Given …")`. When a scenario has stateful variations (different DB/fixture state, error vs. happy path, or the same behaviour on multiple pages), wrap them in `describe("S1: Given …")` with one focused `it()` per stateful variation and shared `beforeEach`/helper setup. Pure input→output checks that need no reset can stay in a short loop inside one `it()`.
- **Never reset state mid-`it()`.** Do not call `cleanup()`, unmount/remount to test a second flow, or run manual `DELETE FROM …` / DB resets inside an `it()` body. The runner's `beforeEach`/`afterEach` only fires between `it()` blocks — reaching for mid-test teardown or chaining unrelated sub-flow helpers is the signal to split into sibling `it()`s under `describe("S<n>: …")`. Keep each `it()` focused (roughly ≤ 50–60 lines).
- **Titles are the documentation.** Every scenario title is a plain string `<id>: Given … When … Then …` on its `it` or `describe` (never built via runner name interpolation). `run_one` selects the scenario by `-t 'S1: Given'`, and review traces it.
- **Check every clause and edge case, and nothing more.** A behaviour that holds in several places (e.g., a list and a detail page, or 4 pages) is checked in each one — as sibling `it()`s under the scenario when each surface needs a fresh render. Use soft assertions where the runner has them so one failure doesn't hide the rest.
- **No real-time sleeps.** Never use `setTimeout`/`sleep` to wait for background work or polling — use fake timers or a deterministic condition/idle wait. Wall-clock waits are slow and flaky.
- **Don't re-test what already works.** Skip a clause or edge case an existing test already checks.
- **Cover everything the task changes.** Green builds only what tests ask for. Everything `Overview` says changes must have a case or an existing test that checks it.
- **Little setup.** Use the project's test helpers. Extract a local helper or `beforeEach` when two cases need the same setup.
- **Tests stand alone.** No import or read of `current-task/` or the Shinobu workspace, and no new dependency (manifest changes belong to green).
- **Fail at the assertion, not on load.** Drive new behaviour through existing entry points (routes, UI, CLI) so the file loads without importing nonexistent modules. Only use dynamic `await import(…)` inside a case when `## Constraints` fixes a new module/export signature — never build `import.meta.glob` or custom file-loader wrappers.
- **Update every old test the task breaks.** Green can't, and each miss costs a handback. Search from the worktree root (covering every test folder, including root `tests/`): for each request, page text, component, and helper the task changes, search every test and test helper for its users, indirect ones included. Open and read each file all the way to its assertions — never decide from `grep | head` — before concluding it still holds.
- **Removed things break old tests now.** If the spec removes something (a prop, a route, a text), update the old tests that still use it, even when they would only fail at `check` once green removes it.

## Prove them

Run `run_file`, or `run_one` per case if you have no `run_file`. Every case must show up in the output, either failing on its own assertion or already passing. An already-passing case is fine: leave it and count it. Anything else, such as a load error or a failure in setup, is yours to fix.

`run_all` needn't pass. Run `check` and fix what it finds in your tests, except errors about code that doesn't exist yet.

## Prove nothing is missing

Before you reply, walk `spec.md` again: every `Overview` requirement and edge case (once per place it holds), every `Constraints` contract, and every changed request, page text, component and helper needs a case, or an existing test that checks it or was updated. Fix any gap now, because green builds only what you tested.

In your reply, list only the exceptions: anything you skipped because an existing test already checks it (name that test).

Result: `- plan: done | <n> cases, <k> already passing` (when run by `sheep-plan`), or `- red: done | <n> cases, <k> already passing` (when run by `sheep-red`).

## Rework

Add or fix only the tests named in the findings (from review or green), including existing tests green found broken by the task's change.

Result: `- red: done | fixed <review|green> findings`.
