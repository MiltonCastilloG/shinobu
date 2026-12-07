# Test run: scenarios.v3 (one Gherkin sentence per scenario)

Branch `scenario-sentence`, commits `069c3af` (change) and `b578104` (tasks-done row), on top of `main` at `47a6afc`. Run on 2026-12-07.

## Decisions under test (human, 2026-12-07)

1. A scenario is `{ id, scenario, done }`. `scenario` is one plain line: it starts with `Given `, contains `When ` then `Then `, may add `And ` / `But ` clauses, and has at most five outcomes from `Then` onwards. `title`, `given`, `when` and `then` are removed.
2. Scenarios are functional: driven through what a user or API client can see, one per user-visible behaviour with its edge cases folded in, split only when the `When` differs. A small task needs 2–5, a large one rarely more than 8.

## Smoke suite

A fresh clone of `scenario-sentence`, then `python3 install.py` (exit 0) and `python3 test.py`:

- exit 0, `test: all smoke passed`, 109 `ok:` lines, no `fail`;
- `git status` clean afterwards.

`loop_cursor` gains check 11: a v2-shaped entry exits 1 with an errors entry naming `scenario` and the removed fields, and no traceback.

## Hand run of `loop.py next`

On a copy of the loop fixture, with `SHINOBU_WORKSPACE_ROOT` set to the copy:

```json
{"scenario": {"id": "first-scenario", "scenario": "Given a user When they log in (with the user's password) Then it works"},
 "test_file": "tests/loop-fixture.test.py",
 "run_one": "python3 run_tests.py tests/loop-fixture.test.py --case '(^| )first-scenario: Given '",
 "run_all": "python3 run_tests.py", "base_branch": "main", "remaining": 2}
```

`next` packs `{id, scenario}`. `run_one` is byte-identical to what `main` produces on its own fixture.

A copy whose second entry is v2-shaped exits 1:

```json
{"errors": ["scenario 'second-scenario' has removed field(s) title, given, when, then; scenarios.v3 entries are {id, scenario, done}: scenario is one \"Given … When … Then …\" sentence"]}
```

## Test-name check

The name is built as `${c.id}: ${c.scenario}` and matched with the `{case}` regex `(^| )<id>: Given `, both on its own and behind a file prefix, as Vitest matches `-t`.

| id | matches |
| --- | --- |
| `last-session-ignores-deleted` | yes |
| `last-session` | no |
| `deleted` (which appears inside the sentence) | no |

## Before and after: the patient-list sort switch

**Before:** 17 scenarios in `scenarios.v2`, most of them unit-level, such as "When the patient's last session is determined".

**After:** 7 functional scenarios.

1. `default-order-by-last-session` — Given patient Ana whose latest session is a cancelled one from today And patient Bruno with a live session from last week and a deleted session from today And patient Carla with a live session from last month and an unassigned Inbox session from today And patients Dora and Eva each with a live session from yesterday And patient Félix with only a deleted session And patient Gil with no sessions When the therapist opens the patient list Then a switch near the search box offers "by name" and "by last session received" And "by last session received" is selected And the list reads Ana, Dora, Eva, Bruno, Carla, Félix, Gil
   *(folds 8 old scenarios: switch shown, default order, any status counts, deleted ignored, only-deleted is none, Inbox ignored, tie by name, no session at the bottom)*
2. `select-by-name` — Given patients Óscar, beatriz and Álvaro created in that order When the therapist selects "by name" Then the list reads Álvaro, beatriz, Óscar
   *(folds name order, case and accent insensitivity, id order not used)*
3. `order-resets-on-reopen` — Given the therapist selected "by name" When the therapist leaves and reopens the patient list Then "by last session received" is selected again And the list is in last-session order
4. `search-keeps-selected-order` — Given "by name" is selected And patients whose names or notes match "ana" And a patient being edited that does not match When the therapist searches for "ana" Then name matches come before notes matches And each group follows name order And the patient being edited stays appended at the end
5. `order-kept-after-create` — Given "by name" is selected When the therapist creates a patient Then "by name" is still selected And the new patient appears in name order
6. `order-kept-after-edit` — Given "by name" is selected When the therapist renames a patient Then "by name" is still selected And the patient moves to its new name position
7. `inbox-picker-unchanged` — Given an unassigned Inbox session When the therapist opens its patient picker Then the picker shows no sort switch And lists patients in its existing order

Create and edit stay separate because their `When` differs.

## Scope

`git diff main --stat`: 21 files, all named in the worker prompt or found by its grep. Beyond the prompt's list: the ad-hoc rule and its committed `.cursor` copy (a grep hit, kept equal by `rule_drift`) and `docs/SHINOBU_NEXT_STEPS.md:26` (a grep hit).

## After the merge

`loop.py` rejects `scenarios.v2` files. A task that was between its scenarios gate and close when this merged needs its `scenarios.json` rewritten in the v3 shape.
