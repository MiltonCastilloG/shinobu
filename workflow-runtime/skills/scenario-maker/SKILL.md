---
name: scenario-maker
description: "Write scenarios.json (an ordered array of one-sentence Gherkin scenarios) from the spec the caller packed. Defines what to build — not how."
---

# Scenario Maker

Turn a **spec** into **`scenarios.json`**: an ordered array of scenarios, each one plain Gherkin sentence (`Given … When … Then …`). Write only at the **output path the caller's prompt gives** (usually `current-task/scenarios.json` under the worktree). Read the spec **only** at the spec path the caller packed. **What** to build — not **how**.

Scenario schema: [scenario-format.md](scenario-format.md) (single source of truth).

This is a transform, not an interview. You cannot reach a human. Product questions belong on the spec, not here.

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Spec path | Yes | Absolute or repo-relative path the caller packed |
| Output path | Yes | `scenarios.json` path the caller packed — never invent it |

## Procedure

```
Task Progress:
- [ ] Read the spec at the packed path
- [ ] Stop without write if the spec cannot yield testable scenarios
- [ ] Draft scenarios (merge or split, then order by dependency)
- [ ] Write only at the caller's path (full write or append)
- [ ] Report summary
```

### Step 1: Read the spec

Read the spec file at the path the caller packed. Do not search for another spec. Do not interview. Do not load chat as the source of truth.

### Step 2: Incomplete spec → write nothing

The spec is incomplete when it lacks testable outcomes, bounded scope, or acceptance needed for checkable scenarios — or when a requirement is too vague to turn into a scenario without inventing product specifics.

Then:

- Write **no file** (do not create or overwrite `scenarios.json`).
- Return `spec_incomplete: true` and a `gaps` list of what the spec is missing.
- Keep `open_questions` empty. Do **not** raise product-design questions. The caller re-sends spec work with those gaps.

Do not invent unstated specifics. Do not draft around a hole.

### Step 3: Draft scenarios

Follow [scenario-format.md](scenario-format.md).

1. **Functional, not unit-level.** Drive and check each scenario through what a user or API client can see (a page, a request, a response), never through an internal function or computed value. One scenario per user-visible behaviour: fold its edge cases into the same sentence as extra `Given` / `And` setup and `And` outcomes while they share the same `When`.
2. **Split** only when the `When` differs (a different user action) or the sentence would exceed five outcomes from `Then` onwards. A small task usually needs 2–5 scenarios, a large one rarely more than 8; more than 8 means unit-level scenarios — merge them. Every spec requirement must still appear in some scenario's outcomes.
3. **Order** by dependency (prerequisites first). Array order is the dependency order.
4. Give each scenario a stable, unique, kebab-case `id` and one `scenario` sentence on one line, starting with `Given ` and containing `When ` then `Then `. Set `done: false`.
5. Fill `feature` with the title and one As a / I want / So that set. Every scenario must be checkable against the finished work.

### Step 4: Write

Write **only** when the spec was sufficient (`spec_incomplete` is false).

- **No scenario with `done: true`** (missing file, or a file with none done): write the full ordered JSON file at the caller's path.
- **Amend** (file exists with any `done: true`): append each new scenario as a new object with `done: false` at the end of `scenarios`. Do not rewrite, reorder, or touch any entry with `done: true`.

Create the parent directory if missing. The file must be valid JSON. Do not write any other files.

### Step 5: Report

Summarize: spec path, scenarios path, scenario count (and ids), whether this was a full write or an append, or `spec_incomplete` + `gaps`.

## Safety rules

- Never edit application code or specs
- Never write except at the caller's `scenarios.json` path
- Never set `done: true` — only the loop does
- Never raise product-design `open_questions`
- Never rewrite an entry with `done: true`
- When the spec is incomplete, write nothing and report `spec_incomplete`
