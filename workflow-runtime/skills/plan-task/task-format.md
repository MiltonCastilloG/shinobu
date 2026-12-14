# Task format: `spec.md` and `log.md`

Two Markdown files per task, in `current-task/` in the worktree: `spec.md` is the contract, `log.md` is the record. This is the single format doc; every skill that touches them points here.

## `spec.md`: the contract

Plan writes it. Red, green, build and review read all of it; refactor never reads it. Green reads it as context but builds what the tests ask for, so a behaviour no test checks won't get built. After plan, nobody changes it, with one exception: red (or build, in variant A) may append a missing scenario at the end of Scenarios.

It says what the app does, not how to build it: no file names except under `Tests to update`, and no implementation notes.

```markdown
# <task title>
Project: <project> · Slug: <slug> · Base: <branch> · Build: split | merged
Source: <file>: <task row, if the user named one>

## Overview
What changes for the user and why, in a short paragraph or two. What stays the same. Defaults plan picked.

## Scenarios
- S1: Given … When … Then … And …
  - <edge case> → <what happens>
  - Tests to update: <test file>: <what it checks that changes>; …
- S2: Given … When … Then …
  - Tests to update: none found
```

## Writing scenarios

A scenario is one user flow. Its sentence becomes the test's title, and the titles are the documentation of what the app does, so write it to be read.

- **One flow, one scenario, one `When`.** The sentence is the main outcome, in plain words: rarely more than one `And` or `But`.
- **Edge cases are rows** under it: `<what's different> → <what happens>`. If two scenarios share a `When`, one becomes a row of the other. Keep only edge cases this task creates and a user could hit. Rows are checked inside the scenario's one test case, not as cases of their own.
- **From the outside.** Drive and check it through a page, a request or a real run, never an internal function. A rule like "one at a time" is a result the outside can see.
- **New behaviour only.** What already works gets no scenario; say in Overview that it stays the same.
- **Say what goes away.** A behaviour the task removes (a page no longer opens, a message no longer shows) is a clause or a row, so the tests that expect it get updated.
- **Exact values.** Keep messages, status codes, addresses and timings exactly as the user will see them.
- **3–6 is usual, 8 is the most.** Before you finish, reread the list and merge.

Too many:
- S1: Given a full cart When the customer pays Then the order is placed.
- S2: Given a full cart When the customer pays Then the cart is emptied.
- S3: Given a declined card When the customer pays Then no order is placed.

Right:
- S1: Given a full cart When the customer pays Then they get an order number And their cart is emptied
  - declined card → "Card declined", the cart is kept, no order
  - card expires while paying → the same
  - Tests to update: checkout-page: expects the cart page after paying; orders-route: expects no order number in the response

## Tests to update

Every scenario ends with this row: the existing tests whose expectations this scenario changes, each with a few words on what changes, or `none found`. Find them by searching, not by memory: for each request, page text, component and helper the scenario changes, search every test and test helper for its users, indirect ones included (a test that uploads only to set up billing). Search the whole task worktree from its root, never the Shinobu workspace around it, so every folder the project's test commands run is covered, not only the source folders. `none found` means you searched.

The list helps red; it is not complete. Red searches again and updates every old test the task breaks, listed or not.

## `log.md`: the record

Append-only, one line per step, plus indented findings under `review` or `green: changes → red`. Only Shinobu writes it: each sheep ends its reply with `Result:` and its line, and Shinobu copies that in. Review and ship read it. Build sheep don't: Shinobu passes each one the findings routed to it when she spawns it. Variant A (`merged`) logs `build: done` in place of the red, green and refactor lines.

Variant B (`split`):

```markdown
- plan: done
- red: done | 6 cases, 1 already passing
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

Variant A (`merged`):

```markdown
- plan: done
- build: done
- review: changes → build
  - [major] <one line per finding>
- build: done | fixed review findings
- review: pass
```

## Next step

Read it off the last log line:

- `plan: done` → `red` (split) or `build` (merged)
- Variant B (`split`): `red: done` → `green`; `green: changes → red` → `red` (once per task); `green: done` (including `| disputed: <case>`) → `refactor` → `review` (always, including in rework)
- Variant A (`merged`): `build: done` → `review` (no `green` or separate `refactor` sheep)
- `review: changes → x` → `x` (`build` in A; `red` or `green` in B)
- `fix: … → x` → `x`
- `review: pass` → wait for `sync`
- `<step>: paused | questions` (`ship: paused | conflict` for ship) → that same step (`plan`, `refactor`, `review` or `ship`), re-spawned with the user's answers. It resumes from the files.
- `ship: stopped | red: <test>` → `green` (B) or `build` (A), with the failure as findings, then on through `review`.
- `ship: stopped | base …` or `| git: …` → Shinobu tells the user; the next `sync` re-spawns ship.
- `<step>: stopped | <reason>` → Shinobu fixes what is outside the task and re-spawns `<step>` once, or tells the user.

A direct fix by Shinobu appends `fix: <what> → <next step>`.

## Who changes what

- `spec.md`: plan writes it; only red (or build, in variant A) may append scenarios. Nobody else edits it, so a `Tests to update` row that turns out incomplete stays as plan wrote it.
- `log.md`: only Shinobu writes it. She copies each sheep's `Result:` lines word for word, findings included, and adds her own `fix:` lines. Nothing is rewritten.
- Ship copies both files (`spec.md` as what was built, `log.md` through `review: pass` as how it went) into the project's `docs/archive/<slug>/` before committing, and reports `ship: done | merged to <base>` in its prose return.
