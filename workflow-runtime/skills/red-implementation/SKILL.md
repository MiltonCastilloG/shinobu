---
name: red-implementation
description: "Write the tests for a whole task: a case for every scenario in spec.md, each failing for the right reason. Never touches implementation."
---

# Red Implementation

Write a case for every scenario in `spec.md` into the task's test file, and prove each one fails for the right reason. Never touch implementation. Rough is fine; refactor tidies later.

## Write the cases

- One case per scenario, and no extra task cases beyond `spec.md`'s Scenarios. Group them as you see fit, in the project's own runner and conventions.
- Each test name is `<id>: ` plus the scenario sentence, copied from `spec.md`: `S1: Given … When … Then …`. Write it as a plain string, not through the runner's name interpolation. `run_one` selects a case by it, and review traces it.
- Each case checks *every* `Then`, `And` and `But` clause. Use soft assertions where the runner has them, so one failure doesn't hide the rest.
- Tests stand alone: no import or read of `current-task/` or the Shinobu workspace, and no new dependency.
- Code that doesn't exist yet must fail at the assertion, not on load. Import it inside the case, or drive the behaviour from outside (a page, a request, a command).
- Existing tests broken by the task's own change are always in scope: search the whole suite for them (Design's list may be incomplete) and update them too. Green can't.

## Prove them

Run `run_file`, or `run_one` per case if you have no `run_file`. Every case must show up in the output, either failing on its own assertion or already passing. An already-passing case is fine: leave it and count it. Anything else, such as a load error or a failure in setup, is yours to fix.

`run_all` needn't pass. Run `check` and fix what it finds in your tests, except errors about code that doesn't exist yet.

Log `- red: done | <n> cases, <k> already passing`.

## Rework

Add or fix only the tests named in the findings (from review or green), including existing tests green found broken by the task's change. If review named a missing scenario, append it at the end of `spec.md`'s Scenarios. Change nothing else there.
