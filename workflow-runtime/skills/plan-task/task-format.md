# Task format: `spec.md` and `log.md`

Two Markdown files per task, in `current-task/` in the worktree: `spec.md` is the contract, `log.md` is the record. This is the single format doc; every skill that touches them points here.

## `spec.md`: the contract

Plan writes it. Every sheep reads all of it, green and refactor included: the tests say what must pass, the spec and design say why and what shape to build. After plan, nobody changes it, with one exception: in rework, red (or build, in variant A) may append new scenarios at the end of Scenarios.

```markdown
# <task title>
Project: <project> · Slug: <slug> · Base: <branch> · Build: split | merged
Source: <task row, if the user named one>

## Spec
What and why, in a few lines. Requirements as a short list (R1, R2, …). Defaults plan picked.

## Scenarios
- S1 (R1, R2): Given … And … When … Then … And … But …
- S2 (R3): Given … When … Then … And … But …

## Design
Owning modules, changed contracts, callers and existing tests affected.
```

## Writing scenarios

A scenario is one thing that happens (a user action, a request, a restart) and everything that should follow from it.

- **One `When`, one scenario.** If two share a `When`, merge them: more starting states go in the `Given`, more results become `And`, and what must not happen becomes `But`.
- **From the outside.** Drive and check it through a page, a request or a real run, never an internal function. A rule like "one at a time" is a result the outside can see.
- **New behaviour only.** What already works and has tests gets no scenario; name those tests in Design.
- **3–6 is usual, 8 is the most.** Before logging `plan: done`, reread the list and merge.

Too small:
- S1: Given a full cart When the customer pays Then the order is placed.
- S2: Given a full cart When the customer pays Then the cart is emptied.
- S3: Given a declined card When the customer pays Then no order is placed.

Merged:
- S1 (R1, R2): Given one customer with a valid card And another whose card is declined When each pays for a full cart Then the first gets an order number And their cart is emptied And the second sees "Card declined" But keeps their cart And no order is placed for them.

## `log.md`: the record

Append-only, one line per step, plus indented findings under `review` or `green: changes → red`. Shinobu, review and ship read it. Build sheep don't: Shinobu passes each one the findings routed to it when she spawns it. Variant A (`merged`) logs `build: done` in place of the red, green and refactor lines.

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
- `<step>: paused | questions` → that same step (`plan`, `refactor`, `review` or `ship`), re-spawned with the user's answers. It resumes from the files.
- `<step>: stopped | <reason>` → Shinobu fixes what is outside the task and re-spawns `<step>` once, or tells the user.

A direct fix by Shinobu appends `fix: <what> → <next step>`.

## Who changes what

- `spec.md`: plan writes it; only red (or build, in variant A) may append scenarios, in rework. Nobody else edits it.
- `log.md`: every sheep appends one line when it finishes or stops; review and `green: changes → red` add indented finding lines; Shinobu appends `fix:` lines. Nothing is rewritten.
- Ship copies both files (`spec.md` as what was built, `log.md` through `review: pass` as how it went) into the project's `docs/archive/<slug>/` before committing, and reports `ship: done | merged to <base>` in its prose return.
