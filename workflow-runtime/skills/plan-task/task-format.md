# Task format: `spec.md` and `log.md`

Two Markdown files per task, in `current-task/` in the worktree: `spec.md` is the contract, `log.md` is the record. This is the single format doc; every skill that touches them points here.

## `spec.md`: the contract

Plan writes it. Red, green and review read all of it; refactor never reads it. Green reads it as context but builds what the tests ask for, so a behaviour no test checks won't get built. After plan, nobody changes it.

`spec.md` is a light spec: it holds the full settled requirements under `## Overview` and, when the user's settled spec fixes them, a `## Constraints` section for fixed names, signatures, paths or error boundaries. It has no `## Scenarios` and no `Tests to update` — the executable failing tests in `test_file` (with `S1: Given …` titles) *are* the scenarios.

Don't invent implementation notes or file names the user didn't fix.

```markdown
# <task title>
Project: <project> · Slug: <slug> · Base: <branch>
Source: <file>: <task row, if the user named one>

## Overview
The full settled spec: every requirement, exact values (messages, status codes, addresses, timings), what stays the same, and defaults plan picked.

## Constraints (only when the settled spec fixes them)
Module paths, exported names, signatures, or error-handling boundaries fixed by the user's settled spec.
```

## Writing scenarios

A **scenario** (`S1: Given … When … Then …`) is one user-facing flow — the documentation of what the app does, written directly as a plain-string title in the task's test file(s). Keep scenarios to **3–6 usual, rarely > 8**: merge flows that share the same user action so the spec stays readable and you don't duplicate full-flow boilerplate.

A **test case (`it` / `test`)** is the runner's unit of isolation (`beforeEach` / `afterEach`), not a 1:1 mirror of scenario count:
- **Simple scenario (one state, no teardown needed):** write a single `it("S1: Given … When … Then …", …)`.
- **Scenario with stateful variations or multiple surfaces** (different preconditions, error vs. happy path, multiple pages/routes): group them under `describe("S1: Given … When … Then …", () => { … })` with one focused `it("<variation>", …)` per stateful branch, sharing setup in `beforeEach` or a local helper. Because `run_one` matches `-t 'S1: Given'` against the full `<describe> <it>` name, this keeps scenario filtering and review traceability intact while giving every variation clean runner isolation.

Rules for scenarios:
- **One flow, one `When`.** State the main outcome in plain words (rarely more than one `And` or `But`).
- **Variations belong under the scenario.** If two flows share a `When`, make the second a variation under the first scenario rather than a new `S<n>:`. Keep only edge cases this task creates and a user could hit.
- **From the outside.** Drive and check through a page, request, or real run — never an internal function.
- **New behaviour only.** What already works gets no scenario; state in `Overview` that it stays the same.
- **Say what goes away.** A removed behaviour (route, prop, message) is checked so old tests expecting it get updated.
- **Exact values.** Keep messages, status codes, addresses, and timings exactly as the user sees them.

Too many scenarios:
- `S1: Given a full cart When the customer pays Then the order is placed`
- `S2: Given a full cart When the customer pays Then the cart is emptied`
- `S3: Given a declined card When the customer pays Then no order is placed`

Right (1 scenario, isolated cases):
- `describe("S1: Given a full cart When the customer pays Then they get an order number And their cart is emptied", …)`
  - `it("places the order and empties the cart", …)`
  - `it("declined or expired card shows 'Card declined', keeps cart, creates no order", …)`

## `log.md`: the record

Append-only, one line per step, plus indented findings under `review` or `green: changes → red`. Only Shinobu writes it: each sheep ends its reply with `Result:` and its line, and Shinobu copies that in. Review and ship read it. Build sheep don't: Shinobu passes each one the findings routed to it when she spawns it.

```markdown
- plan: done | 6 cases, 1 already passing
- green: done
- refactor: done
- review: changes → green
  - [blocking] <one line per finding>
  - [major] <one line per finding>
- green: done | fixed review findings
- refactor: done
- review: pass
  - [minor] <optional non-blocking suggestion>
  - [nit] <optional non-blocking suggestion>
```

## Next step

Read it off the last log line:

- `plan: done` → `green`
- `green: changes → red` → `red` (once per task); `red: done` → `green`; `green: done` (including `| disputed: <case>`) → `refactor` → `review` (always, including in rework)
- `review: changes → x` → `x` (`red`, `green`, or `refactor`)
- `fix: … → x` → `x`
- `review: pass` → wait for `sync`
- `<step>: paused | questions` (`ship: paused | conflict` for ship) → that same step (`plan`, `refactor`, `review` or `ship`), re-spawned with the user's answers. It resumes from the files.
- `ship: stopped | red: <test>` → `green`, with the failure as findings, then on through `review`.
- `ship: stopped | base …` or `| git: …` → Shinobu tells the user; the next `sync` re-spawns ship.
- `<step>: stopped | <reason>` → Shinobu fixes what is outside the task and re-spawns `<step>` once, or tells the user.

A direct fix by Shinobu appends `fix: <what> → <next step>`.

## Who changes what

- `spec.md`: plan writes it; nobody else edits it.
- `log.md`: only Shinobu writes it. She copies each sheep's `Result:` lines word for word, findings included, and adds her own `fix:` lines. Nothing is rewritten.
- Ship copies both files (`spec.md` as what was built, `log.md` through `review: pass` as how it went) into the project's `docs/archive/<slug>/` before committing, and reports `ship: done | merged to <base>` in its prose return.
