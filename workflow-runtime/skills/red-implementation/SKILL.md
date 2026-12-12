---
name: red-implementation
description: "Write the tests for a whole task: one lean functional case per scenario in spec.md, each failing for the right reason. Never touches implementation."
---

# Red Implementation

Read all of `spec.md` first (format: [task-format.md](../plan-task/task-format.md)). Write one case for every scenario into the task's test file, and prove each one fails for the right reason. Never touch implementation.

Keep it lean: the shortest tests that would fail if the behaviour were wrong. Rough is fine; refactor tidies later.

## Write the cases

- **One functional case per scenario.** Drive the whole flow from outside (a page, a request, a command). The scenario's edge-case rows go in the same case, as a short table of input and expected result.
- **Titles are the documentation.** Each test title is `<id>: ` plus the scenario's Gherkin sentence, copied from `spec.md`: `S1: Given … When … Then …`. Write it as a plain string, not through the runner's name interpolation. `run_one` selects a case by it, and review traces it.
- **Check every clause and row, and nothing more.** A clause that holds in several places (a list and a detail page, upload and Inbox) is checked in each one. Use soft assertions where the runner has them, so one failure doesn't hide the rest.
- **No real-time sleeps.** Never use `setTimeout`/`sleep` to wait for background work or polling — use fake timers or a deterministic condition/idle wait.
- **Don't re-test what already works.** Skip a clause or row an existing test already checks, and name that test in your reply.
- **Cover everything the task changes.** Green builds only what tests ask for. If something Overview says changes has neither a scenario nor an existing test that checks it, append a scenario at the end of `spec.md`'s Scenarios and test it.
- **Little setup.** Use the project's test helpers. Add one of your own only when two cases need it.
- Tests stand alone: no import or read of `current-task/` or the Shinobu workspace, and no new dependency.
- Code that doesn't exist yet must fail at the assertion, not on load. Import it inside the case, or drive the behaviour from outside.
- **Update every old test the task breaks.** Green can't, and each one you miss costs a handback. Start with each scenario's `Tests to update` row, but it is plan's list and may be incomplete, so search again yourself from the worktree root (covering every test folder, including root `tests/`): for each request, page text, component and helper the task changes, search every test and test helper for its users, indirect ones included (a test that uploads only to set up billing). Open and read each file you find all the way to its assertions — never decide from `grep | head` — before concluding it still holds.

## Prove them

Run `run_file`, or `run_one` per case if you have no `run_file`. Every case must show up in the output, either failing on its own assertion or already passing. An already-passing case is fine: leave it and count it. Anything else, such as a load error or a failure in setup, is yours to fix.

`run_all` needn't pass. Run `check` and fix what it finds in your tests, except errors about code that doesn't exist yet.

## Prove nothing is missing

Before you reply, go through `spec.md` again and fill in this list. An empty right side is yours to fix now: after this, green builds only what you tested.

- **Each scenario clause and edge-case row**, once per place it holds → the case or existing test that checks it.
- **Each `Tests to update` entry** → updated, or why it still holds.
- **Each thing the task changes** (request, page text, component, helper) → the existing tests that use it: updated, or why they still hold. Mark the ones no `Tests to update` row named.

Put the list in your reply, one short line each.

Result: `- red: done | <n> cases, <k> already passing`.

## Rework

Add or fix only the tests named in the findings (from review or green), including existing tests green found broken by the task's change. If review named a missing scenario, append it at the end of `spec.md`'s Scenarios. Change nothing else there.
