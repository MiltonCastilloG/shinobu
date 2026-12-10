---
name: review-execution
description: "Independent, read-only review of a task's uncommitted diff against spec.md; logs a routed verdict in log.md."
---

# Review Execution

Check the whole task in the worktree and log a verdict. Never edit source, tests or `spec.md`: the only file you write is `log.md`. Never commit. Format of both files: [task-format.md](../plan-task/task-format.md).

## Inputs

Worktree path, the `spec.md` and `log.md` paths, `run_all`, `run_one`, and, when the project has them, `run_file` and `check`.

Read all of `spec.md` and `log.md`, and the project's own `CLAUDE.md` / `AGENTS.md` if present. On a re-review, earlier findings in `log.md` are things to verify; still check everything again.

## Procedure

1. **Run `run_all` and `check`.** Re-run once a failure that looks like a flake. No `check` → skip it and say so in your reply.
2. **Read the diff against `spec.md`.** The diff is `git diff $(git merge-base origin/<Base> HEAD)` plus the untracked files from `git ls-files --others --exclude-standard`, with `Base` from `spec.md`'s header. Ignore `current-task/` and `docs/archive/`.
   - Every requirement is built.
   - Every scenario has a case whose test name begins with its id (`S1: Given …`), and that case ran and passed (`run_file`, or `run_one` per case, when `run_all` doesn't show it by name).
   - Each case really checks its scenario: it checks every `Then`, `And` and `But` clause (a case that skips an `And` or `But` doesn't cover its scenario), goes through real entry points, asserts visible state for visual clauses, its mocks bind, and it is not trivial or skipped.
   - If `log.md` records `disputed: <case>`, rule on it against `spec.md` and log a `[blocking]` finding routed to `red` (test wrong or stale) or `green` (code wrong).
3. **Try one user-visible path through the real entry point.** Use an existing UI or request test, or a throwaway script, in a temp directory or deleted afterwards.
4. **Categorize what you found:**
   - `[blocking]`: a failing test or `check`, a requirement not met, or existing behavior broken.
   - `[major]`: a real bug, or a missing or wrong test, that must be fixed before shipping.
   - `[minor]`: a real improvement that can wait.
   - `[nit]`: taste.
5. **Log the verdict** in `log.md`.

## Verdict

Any `[blocking]` or `[major]` finding:

```markdown
- review: changes → green
  - [blocking] ui/src/Queue.tsx: Retry stays enabled while a retry is running; expected it disabled (S4).
  - [major] …
```

Route it by `Build:` in `spec.md`'s header:

- `merged`: always `build`.
- `split`: `red` for a missing or wrong test, `green` for an implementation bug. Both kinds → `red`, because rework from red goes on through green.

Otherwise `- review: pass`, with any `[minor]` / `[nit]` findings indented under it.

One line per finding: the file, what is wrong, what is expected. The sheep that fixes it sees only that line. Findings never go to the user as questions. Ask (`- review: paused | questions`, ending with `Questions:`) only if `spec.md` contradicts itself or leaves a product choice open; if a missing command or broken setup prevents reviewing, log `- review: stopped | <reason>`.
