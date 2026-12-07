---
name: red-implementation
description: "Given one test case (id, scenario), a test-file path, and a run command for that case, add the case to the file's case array and prove it fails right."
---

# Red Implementation

Given one scenario, add it as a case to the task's test file and prove it **fails right**: the run reaches the case's assertion and fails there. Write the test side only. Never write the behavior under test.

Rough is fine: do not polish, generalise or tidy. Duplication and quick code are expected; a later refactor cleans up. Ask only when you cannot continue (see Step 5). Everything else — wording, style, naming, structure, an unfamiliar or unprecedented pattern — decide yourself and note it in your report.

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Worktree path | Yes | Absolute or repo-relative. All work stays inside it |
| Scenario | Yes | `id` and `scenario` — plain strings; `scenario` is one `Given … When … Then …` sentence |
| Test-file path | Yes | The task's test file. The caller owns it — never invent it |
| Run command | Yes | Already resolved; runs this case alone, selected by its id. Never discover, guess, or build it |

When any input is missing, return the question in `open_questions` and stop.

## The test file

One test file per task. It holds an array of cases and one loop over it — plain tests in the project's existing runner, with no step-expression syntax, no Gherkin runner and no `.feature` file. Each case carries the scenario's `id` and `scenario` **verbatim** as string values, plus the code that checks it. The loop names every test `<id>: <scenario>`, built as a plain string, at the top level (no enclosing `describe` or class), so the run command can select one case by `<id>: Given `.

Vitest example:

```ts
import { expect, it } from "vitest";

const cases = [
  {
    id: "hero-cta",
    scenario:
      "Given the home page is open When the hero renders Then a Get started link is visible",
    run: async () => {
      const { renderHome } = await import("./support/render-home");
      const page = await renderHome();
      expect(page.getByRole("link", { name: /get started/i })).toBeVisible();
    },
  },
];

for (const c of cases) {
  it(`${c.id}: ${c.scenario}`, c.run);
}
```

**Standalone.** The test file must run with only the project's own dependencies and code: its existing runner, its product code, and its test support. Never import, read, or reference `scenarios.json`, `current-task/`, anything under the Shinobu workspace, or any package the project does not already depend on. The project must keep working, tests included, if Shinobu is removed.

Follow the project's language and runner; the shape stays the same: a `cases` array, one loop, names `<id>: <scenario>`, which start with `<id>: Given `. Build the name from the strings yourself; do not use the runner's name interpolation (Vitest's `it.each` `$id` quotes and escapes strings, so the name no longer matches them).

## File classes

- **Test files** — the task's test file and the project's other test files.
- **Test support** — fixtures, helpers, hooks, and test config used only by tests.
- **Implementation** — everything the product runs.
- **Generated** files, and **shared** files — package manifests, lockfiles, build and runner config, and anything else both the tests and the product configure — are unowned. Leave them alone. Product code that tests merely import or call is implementation, not shared.

Write only the task's test file and test support. A file you cannot classify: do not edit it; return the question.

## Procedure

```
Task Progress:
- [ ] Check the run command and the project's test runner
- [ ] Add the case to the test file, strings verbatim
- [ ] Write the case's check so it fails at its assertion
- [ ] Run the command (up to 3 runs)
- [ ] Judge the failure; fix your own test and re-run if needed
- [ ] Report
```

### Step 1: Check the setup

Confirm the worktree exists and the project has a test runner that can run the test-file path. Confirm, by reading the command, that it runs this test file and selects this case by its id, not the whole suite. Do not execute it, or any other test command, before Step 4. No runner, or a command that does not select this case: return the question and stop. Do not install a runner or edit runner config; it is shared.

### Step 2: Add the case

Copy `id` and `scenario` into a new case object **unchanged**: no rewording, trimming, or reformatting. Escape them only as the language's string literals require; the string values must equal the scenario's.

- File exists and already holds a case with this `id`: if its `scenario` string equals the scenario's, keep the case and go on to Step 3 for its check; if it differs, return the question.
- File exists otherwise: append the case at the end of the `cases` array. Never edit, reorder, or remove an existing case.
- File does not exist: create it with the `cases` array holding this case and the loop shown above, following the project's existing test conventions (imports, file naming, helpers).

### Step 3: Write the check

Write the case's `run` body: arrange from the `Given` clauses, act on the `When` clauses, and assert every clause from `Then` onwards. Reuse the project's existing test support; add helpers to test support only when needed.

Make missing implementation fail **at the assertion, not at import**. Reach the behavior without importing code that does not exist yet:

- **Lazy import** — resolve the module inside the case body and turn its absence into an assertion failure: for example, catch the import error and fail an assertion naming the missing symbol. A top-level import of missing code breaks the whole file at load, which is a wrong failure.
- **Public surface** — drive and observe the behavior through what the product exposes (HTTP request, DOM query, CLI output, file written), so the assertion fails on a missing result instead of a missing symbol.

Arrange and act must complete against the current code. An action that may not exist yet records its outcome (return value, response, output, or raised error) instead of raising, and the assertion checks it. Never stub, mock out, or pre-create implementation to dodge the failure.

### Step 4: Run, at most 3 times

Run the command. If the case does not fail right (Step 5) because of your own test — a load, import, compile or syntax error in it, or a failure while arranging or acting — fix your test and run again. At most 3 runs in all. Never loosen the assertion, stub implementation, or edit outside your files to change the result. After 3 runs without a right failure, stop and return the question with the last output.

### Step 5: Judge the failure

**Fails right** is exactly this: the test named `<id>: …` ran and failed **on an assertion** that checks a clause from `Then` onwards.

Judge **this** case only. It must appear in the run output, failing as above. A case that is not in the output did not run — runners can exit 0 when a name filter matches nothing — and that is a question.

**Already passing** is a normal outcome, not a question: the case ran and passed against the current code. Do not change the check to make it fail. Report `already passing` with the pass line and return normally.

A load, import, compile, syntax or collection error in your own test, or a failure while arranging or acting, is yours to fix: go back to Step 3 and run again, within the 3-run limit.

Stop and return the question only when you cannot continue:

- an input is missing;
- there is no test runner;
- the command does not select this case;
- the case does not appear in the output;
- getting it right needs a file you may not write;
- still no right failure after 3 runs.

Name which case happened and include the relevant output excerpt. Leave your written files in place for inspection.

### Step 6: Report

- Scenario id
- Files written or extended
- Command run, and how many runs
- The failing-assertion excerpt, or `already passing` with the pass line
- Any choice you made yourself that the caller should know about

## Safety rules

- Write only the task's test file and test support
- Never make a test depend on Shinobu: no import or read of `scenarios.json`, `current-task/`, or the Shinobu workspace, and no dependency the project lacks
- Never edit implementation, generated, or shared files
- Never edit, reorder, or remove an existing case, or change its `id` or `scenario` strings
- Never stage, commit, stash, reset, or check out
- At most 3 runs of the command; never loosen the assertion to change the result
- Ask only for the reasons in Step 5; decide everything else and note it
