---
name: review-execution
description: "Review worktree changes against available current-task files and the git diff; report verdict in summary."
---

# Review Execution

Review implementation in a worktree against the git diff and whatever exists under `current-task/`. Put the verdict in the sheep return `summary` for Shinobu/chat. Do **not** write review JSON, validation JSON, or next-steps handoffs.

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Worktree path | Yes | Absolute or repo-relative |
| Spec path | No | When present, check requirements against it |
| Scenario list path | Yes | Format: [scenario-format.md](../scenario-maker/scenario-format.md) |
| `run_all` command | Yes | Packed by the caller, already resolved; runs the whole suite, not only this task's scenarios |
| Base branch | Yes | The branch the task started from. Used only to take the diff. Never discover or guess it |

Missing the worktree, `run_all`, the scenario list path or the base branch, or a diff that cannot be discovered reliably → return the question in `open_questions` and stop, no verdict.

## Procedure

1. Resolve worktree scope. Read under scope + CONTRIBUTING. **Write nothing.** Never edit app code, specs, or the scenario list. Running `run_all` and verify commands may leave runner caches or reports; that is the only writing allowed.
2. Load prompt / `current-task/` context when present.
3. Inspect the diff: `git diff $(git merge-base <base_branch> HEAD)` plus the untracked files from `git ls-files --others --exclude-standard` (read them); `<base_branch>` comes from your prompt. Plain `git diff` misses new files.
4. Check requirements / verify commands / CONTRIBUTING when material exists.
5. Run the two duties below.
6. Decide pass vs changes-needed vs re-review. Put blocking findings in `summary` (and `open_questions` when blocked). The caller relays the verdict and decides what happens next — review decides nothing itself.

## Duty 1 — Regression check

Run the packed `run_all` command once, against the whole suite. Any failing test is a blocking `[regression]` finding: name the test and include enough of the failure output to reproduce it. Review cannot know whether a failure pre-dates this task — report it as `[regression]` regardless and let the human decide. Missing `run_all` → `open_questions`, no verdict.

## Duty 2 — Scenario compliance

Read the scenario list (format: [scenario-format.md](../scenario-maker/scenario-format.md)); never write it. For every entry with `done: true`, check it is:

- **Present** — a test file in the worktree holds a case whose `id` equals the entry's `id` and whose `given`, `when` and `then` string values equal the entry's exactly (compare the values, not the source escaping), and the loop names that test `<id>: Given <given>, when <when>, then <then>` at the top level. Read any shared setup (hooks, fixtures) that runs for it; setup that alters what the case checks is blocking. Missing or altered → blocking.
- **Passed** — the test named `<id>: …` ran and passed in the Duty 1 run. Skipped, pending, todo, or not executed counts as not passed. When the runner output cannot attribute results to individual tests, say so in `content`, then confirm that no `.skip`, `.only`, filter, or runner config excludes this test file or case and that the run is fully green. Never assume a pass from the `done` flag.
- **Genuinely satisfied** — read the case's body and the implementation it exercises. An assertion that is trivial, skipped, mocked away, or no longer checks what the case's `then` says is blocking. A `done` flag is a claim, not evidence.

Any test, test support, or product file in the diff that imports, reads, or references `scenarios.json`, `current-task/`, or the Shinobu workspace is blocking: the project must run without Shinobu. Report it as `[convention]`.

Any entry still `done: false` at review time is blocking. Missing scenario list → `open_questions`, no verdict. Each finding uses prefix `[scenario-<id>]` with the scenario's id.

## Safety

- Never stage, commit, stash, reset, or check out — including to test whether a failure pre-dates this task.
- Never edit application code or planning files.
- Never force-push, reset hard, or delete worktrees without approval.
- When in doubt, return the question in `open_questions` and stop. You judge the work; you do not judge what the work should have been.
