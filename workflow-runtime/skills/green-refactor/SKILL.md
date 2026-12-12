---
name: green-refactor
description: "Refactor pass 1: audit and simplify the implementation in a task's diff without changing behaviour."
---

# Green Refactor (pass 1: implementation)

Audit and clean up the implementation in the task's diff. Behaviour is frozen, and the tests prove it: leave test files alone in this pass. Read nothing in `current-task/`.

## Scope

Nothing is committed until ship. Inspect:
- the task diff: `git diff $(git merge-base origin/<base branch> HEAD)` plus untracked files (`git ls-files --others --exclude-standard`), ignoring `current-task/`
- **sibling files and shared utilities** where the diff adds helpers, hooks, or queries, so you catch repo-level duplication, boundary leaks, and unused exports

## Smell checklist

Check every item below across the scope and account for each in your Smell Audit (`Checked` / `Fixed` / `Skipped: <reason>`):

1. **Duplication (in-diff & sibling):** repeated hooks, polling loops, or handlers across ≥ 2 modified files, or a new helper duplicating an existing repo helper (grep the repo first). Reuse the existing helper, or extract a shared internal helper/hook when duplicated ≥ 2× across ≥ 8 lines.
2. **Boundary & layout fit:** data access or raw SQL outside the project's DB module, or declarations appended after module-level singleton init (e.g. `export const db = openDb()`). Move queries into the DB module and place declarations in the file's established order.
3. **Dead code & unused exports:** new exports or helpers with 0 external callers (grep the repo). Unexport or delete them; if only tests import a dead production export, leave it and log `Skipped: imported by tests`.
4. **State & type hygiene:** UI state reusing one error/loading slot for unrelated actions, or new `as any` / `as never` casts in the diff. Split orthogonal state slots and replace unsafe casts with proper narrowing or types.
5. **Complexity & nesting:** conditionals nested > 3 levels or overly long/tangled functions in the diff. Flatten with early returns or extract cohesive internal helpers.

## Guardrails

- **Public-contract freeze:** preserve exported API signatures, HTTP routes, DB schemas, and UI selectors asserted by tests. Refactor internals and internal helpers only.
- **One smell per edit-and-verify step:** apply one structural change at a time, then run `run_file` (or `run_all`) and `check`. If an extraction breaks tests twice, revert it by hand and log `Skipped (broke tests)`.

Finish with `run_all` and `check` passing. If every item is genuinely clean, make no edits.
