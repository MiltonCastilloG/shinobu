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
- S1 (R1): Given … When … Then …
- S2 (R1, R2): …

## Design
Owning modules, changed contracts, callers and existing tests affected.
```

## `log.md`: the record

Append-only, one line per finished step, plus review's findings. Shinobu, review and ship read it. Build sheep don't: Shinobu passes each one the findings routed to it when she spawns it. Variant A (`merged`) logs `build: done` in place of the red, green and refactor lines.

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

- `plan` → `red` (split) or `build` (merged)
- Variant B (`split`): `red` → `green` → `refactor` → `review` (always, including in rework)
- Variant A (`merged`): `build` → `review` (no `green` or separate `refactor` sheep)
- `review: changes → x` → `x` (`build` in A; `red` or `green` in B)
- `fix: … → x` → `x`
- `review: pass` → wait for `sync`
- `<step>: paused | questions` → that same step, re-spawned with the user's answers. It resumes from the files.

A direct fix by Shinobu appends `fix: <what> → <next step>`.

## Who changes what

- `spec.md`: plan writes it; only red (or build, in variant A) may append scenarios, in rework. Nobody else edits it.
- `log.md`: every sheep appends one line when it finishes; review adds finding lines under its verdict; Shinobu appends `fix:` lines. Nothing is rewritten.
- Ship copies both files (`spec.md` as what was built, `log.md` through `review: pass` as how it went) into the project's `docs/archive/<slug>/` before committing, and reports `ship: done | merged to <base>` in its prose return.
