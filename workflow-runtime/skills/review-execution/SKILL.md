---
name: review-execution
description: "Independent, read-only review of a task's uncommitted diff against spec.md; returns a routed verdict."
---

# Review Execution

Check the whole task in the worktree and return a verdict. Never edit source, tests, `spec.md` or `log.md`. Never commit. Format of both files: [task-format.md](../plan-task/task-format.md).

## Inputs

Worktree path, base branch, the `spec.md` and `log.md` paths, `run_all`, `run_one`, and, when the project has them, `run_file` and `check`.

Read the project's own `CLAUDE.md` / `AGENTS.md` first, if present. Leave `spec.md` and `log.md` until step 4, so you judge the code before you know what was intended.

Treat anything your prompt or `log.md` says about a failure ("unrelated", "already failing") as a claim, not a fact.

## Procedure

1. **Run `run_all` and `check`.** Capture output to a temp log (e.g. `cmd > /tmp/check.log 2>&1; rc=$?; echo "EXIT:$rc"; grep -iE "warn|deprecated" /tmp/check.log | head -n 10; tail -n 20 /tmp/check.log`) rather than piping into `tail` (pipes mask exit codes), note any warnings in your reply, and inspect the log's failure section only on `exit != 0` (step 4 still confirms every scenario `it()` ran via the summary or a targeted `run_file` check). Re-run once a failure that looks like a flake. No `check` → skip it and say so in your reply. A test that still fails is `[blocking]`, whatever its cause.
2. **Read the diff for bugs.** It is `git diff $(git merge-base origin/<base branch> HEAD)` plus the untracked files from `git ls-files --others --exclude-standard`. Ignore `current-task/` and `docs/archive/`. Look for what a user could hit: errors, double clicks, lost connections, bad or old data.
   - **Test maintainability & isolation:** Tests are the permanent spec and safety net; check the test diff for structural defects that hurt readability or `run_one` isolation — monolithic test files or mega-`it()` blocks (e.g. > ~500 LOC files or > ~100 LOC cases gluing multiple sub-tests together with mid-test state resets like `cleanup()` / `DELETE FROM`), cross-case helper chaining where one scenario's helper couples to another, and leftover red-phase scaffolding (e.g. dynamic existence probes like `import.meta.glob`, dead mocks, or unused helpers).
3. **Try one user-visible path through the real entry point.** Use an existing UI or request test, or a throwaway script, in a temp directory or deleted afterwards.
4. **Now check against the spec.** Read `spec.md` and `log.md`. On a re-review, earlier findings in `log.md` are things to verify; still check everything again.
   - Everything `Overview` (and `Scenarios`, if present) says changes is built, and a test checks it.
   - Every task scenario has a Gherkin title beginning with its id (`S1: Given …`) on its `describe` or `it` — matching `Scenarios` in `spec.md` when present — and every `it()` under it ran and passed (`run_file`, or `run_one` per case, when `run_all` doesn't show it by name).
   - Each case really checks its title and `Overview`'s edge cases (and scenario rows, if present): it checks every clause of the sentence (one that an existing test already checks may be left out), goes through real entry points, asserts visible state for visual clauses, its mocks bind, and it is not trivial or skipped.
   - Every old test the diff changes or deletes: the change is required by what `Overview` (or `Scenarios` / `Tests to update`, if present) changes, and no check was weakened, skipped or removed beyond what the task needs. A test bent to pass is `[blocking]` (`red`); an unrequested rewrite of passing existing tests outside task scope is `[major]` (`red`).
   - If `log.md` records `disputed: <case>`, rule on it against `spec.md` and add a `[blocking]` finding routed to `red` (test wrong or stale) or `green` (code wrong).
5. **Categorize what you found:**
   - `[blocking]`: a failing test or `check`, a scenario or Overview point not met, or existing behavior broken.
   - `[major]`: a real bug, a missing/wrong test, an unrequested rewrite of existing passing tests, or a concrete test-maintainability/isolation defect (leftover red-phase scaffolding, mid-test resets/cross-case coupling, or severe monolithic sprawl) that must be fixed before shipping. Data loss or silent overwrite (e.g. saving an empty form after a swallowed load error), privacy/security violations, or defects that break or hide working UI for some users (e.g. `aria-hidden` on visible interactive content) are always `[major]` or `[blocking]`, never `[minor]`.
   - `[minor]`: a real improvement that can wait.
   - `[nit]`: taste.
6. **Give the verdict.**

## Verdict

End your reply with `Result:` and the verdict in the form below. Shinobu copies it into `log.md`. Any `[blocking]` or `[major]` finding:

```markdown
- review: changes → green
  - [blocking] ui/src/Queue.tsx: Retry stays enabled while a retry is running; expected it disabled (S4).
  - [major] …
```

Route it to `red` for a missing, wrong, or unrequested-rewritten test (including behaviour in `spec.md` that isn't built and no test checks — green builds only what tests ask for); `green` for an implementation bug; `refactor` for behaviour-preserving test-maintainability/isolation cleanup only (when implementation and spec coverage are sound). Mixed routes → `red` if `red` is needed, else `green`, because rework runs on through `refactor` and `review`.

Otherwise `- review: pass`, with any `[minor]` / `[nit]` findings indented under it.

One line per finding: the file, what is wrong, what is expected. Every `[blocking]` or `[major]` needs proof you saw: a failing test, steps that show the bug, or the clause and the code or test that misses it. No proof → `[minor]`. The sheep that fixes it sees only that line. Findings never go to the user as questions. Ask (result `- review: paused | questions`, then `Questions:`) only if `spec.md` contradicts itself or leaves a product choice open; if a missing command or broken setup prevents reviewing, the result is `- review: stopped | <reason>`.
