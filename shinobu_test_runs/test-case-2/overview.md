# Test case 2: overview

Numbers only. Filled from Test Run 7 (2026-12-11). "–" means "not measured". Fill each cell from the run's report in [`test_runs/case-2-test-1/`](test_runs/) and name the section in the Source row. Costs are Sonnet 5.5 list-price equivalents.

## 1. Test Run 7: task 5.2 fiscal-profile-and-recipient-fields

| | B (split) | Direct | A (merged), optional | Reference `20d37a6` |
|---|---|---|---|---|
| Source | [TEST_RUN_7](test_runs/case-2-test-1/CASE_2_TEST_1.md) §1, §4 | §1, §4 | §1, §4 | `git diff --numstat 0e3d8a2 20d37a6`; [`definition.md`](definition.md) §3 |
| Model | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | Gemini 4 Carbon |
| Cost | $2.97 | $1.20 | $1.73 | – |
| Cost vs Direct | 2.48× | 1× | 1.44× | – |
| Active time (min) | 14.4 (start to finish) | 5.0 | 6.8 (start to finish) | – |
| Wall time | 14.4 min | 5.0 min | 6.8 min | – |
| API calls | 119 | 32 | 65 | – |
| Transcripts | 8 | 1 | 4 | – |
| Sheep spawned | 7 | 0 | 3 | – |
| Tokens, all kinds | 9.86 M | 3.94 M | 5.74 M | – |
| Output tokens | 82,843 | 32,799 | 44,823 | – |
| Stops | 0 | 0 | 0 | – |
| Questions to the user mid-run | 0 | 0 | 0 | – |
| Waiting for the user mid-run | 0 min | 0 min | 0 min | – |
| Rework loops (green to red handbacks) | 1 ($0.28, 2.4 min) | – | 0 | – |
| Review rounds | 1 | – | 1 | – |
| Scenarios | 9 (8 from plan + S9 added by red) | – | 6 | – |
| Feature lines | +501 −26, 11 files | +657 −24, 12 files | +534 −28, 11 files | +811 −47, 12 files |
| Test and helper lines | +1,119 −11, 4 files | +725 −1, 7 files | +607 −0, 4 files | +1,169 −4, 6 files |
| Existing test and helper files changed (with removed or changed lines) | 3 changed, 2 with removed or changed lines (`TherapistProfile.functional` +35 −8, `fakeApi` +97 −3); `db.test.ts` +1. 1 new task file | 4 changed, 1 with a removed line (`PatientList.functional` +41 −1); `db.test.ts` +1, `TherapistProfile.functional` +71, `fakeApi` +70. 3 new files | 3 changed, none with removed lines (`db.test.ts` +1, `Inbox.test.tsx` +3, `fakeApi` +31). 1 new task file | 5 files changed: 4 test files gained +588 lines and lost none; 1 helper +89 −4. 1 new task test file |
| Red (or build) cost and active time | first red $0.87 · 4.0 min; with handback $0.98 · 5.2 min | – | build $1.00 · 4.7 min | – |
| Red's share of cost | 29% first red, 33% with handback | – | 58% (build) | – |
| `pnpm test:all`, run 1 | exit 0 (103 task tests) | exit 0 (94 task tests; 4 + 3 new backend/UI files) | exit 0 (100 task tests) | exit 0 (100 tests in the task suites) |
| `pnpm test:all`, run 2 | exit 0 | exit 0 | exit 0 | exit 0 |
| `pnpm check` / `pnpm typecheck` | clean (1 warning) / clean | clean (1 warning) / clean | clean (1 warning) / clean | clean (1 warning) / clean |
| Requirement checklist (of 25) | 23 of 23 scored (C21 met, C25 holds; not scored) | 23 of 23 scored | 23 of 23 scored | 23 of 23 scored |
| Probes passed (of 12 scored) | 12 | 12 | 12 | 12 |
| Deliberate breaks caught (of 15; run only) | 14 (missed M6) | 14 (missed M14) | 14 (missed M10) | 14 (missed M7) |
| Cross-tests: real gaps found in others | – (skipped) | – (skipped) | – (skipped) | – (skipped) |
| Contamination reads found | 0 | 0 | 0 | – |
| LLM judge — Code Quality (1–5) | 3.0 | 4.5 | 4.5 | 4.5 |
| LLM judge — Readability (1–5) | 3.0 | 4.5 | 4.5 | 4.0 |
| LLM judge — Overall (1–5) | 3.0 | 4.5 | 4.5 | 4.3 |
| Label | TODO: ask the user | TODO: ask the user | TODO: ask the user | – |

## 2. Cost and active time by phase

Each cell is active minutes · cost.

| Phase | B | Direct | A |
|---|---|---|---|
| Start and plan | 1.2 · $0.42 | 0.6 · $0.34 (reading) | 1.0 · $0.45 |
| Red (Direct: tests) | 4.1 · $0.92 | 2.2 · $0.37 | – (A: build 4.8 · $1.04) |
| Green (Direct: feature code) | 4.2 · $0.89 | 1.5 · $0.42 | – (in build) |
| Rework: red again | 1.3 · $0.17 | – | – |
| Rework: green again | 1.1 · $0.11 | – | – |
| Refactor | 1.5 · $0.23 | – | skipped by build |
| Review | 1.0 · $0.20 | – | 1.0 · $0.20 |
| Fix rounds, if any | – | – | – |
| Commit (Direct) | wrap-up 0.2 · $0.04 | 0.7 · $0.07 | wrap-up 0.2 · $0.04 |
| **Total** | **14.4 · $2.97** | **5.0 · $1.20** | **6.8 · $1.73** |

## 3. Red's first run, by what it did

| What red did | Time (s) | Output tokens |
|---|---:|---:|
| Read and plan | 102 | 11,516 |
| Write the new tests | 66 | 14,494 |
| Update existing test and helper files | 0 (none; 2 fixed later in the handback, 73 s, 2,102 output tokens) | 0 |
| Run tests, log, report | 73 | 7,929 |
| Whole first red | 241 | 33,939 |

## 4. Reference points from test case 1, for the same rows

From [`../test-case-1/overview.md`](../test-case-1/overview.md), task 2.12. Not the same task.

| | TR3 Direct | TR3 A | TR3 B | TR4 B adjusted, without fix |
|---|---|---|---|---|
| Cost | $0.95 | $2.28 | $3.97 | $3.28 |
| Active time (min) | 3.9 | 10.1 | 19.9 | 15.9 |
| Feature lines | +213 −29 | +228 −32 | +261 −46 | +262 −44 (final code) |
| Deliberate breaks caught | 8 of 15 | 13 of 13 | 12 of 15 | 12 of 15 (final code) |
| Red including rework | – | – | $2.29 · 12.1 min | $1.70 · 8.8 min |
| Existing test files changed | – | – | – | 15 files and 2 helpers |

## 5. Measured before any run (the base and the reference)

| | Base `0e3d8a2` | Reference `20d37a6` |
|---|---|---|
| `pnpm test:all` | exit 0 twice (29 s, 29 s) | exit 0 twice (30 s, 29 s) |
| Backend unit · ui unit | 192 · 152 | 196 · 152 |
| Functional ui · backend · booking-api · booking-ui | 31 · 48 · 3 · 1 | 33 · 51 · 3 · 1 |
| Task tests (files) | 94 (4) | 100 (5) |
| `pnpm typecheck` | exit 0 (8 s) | exit 0 (7 s) |
| `pnpm check` in `worktrees/` | exit 1, 0 files | exit 1, 0 files |
| `pnpm check` outside `worktrees/` | exit 0, 184 files, 1 warning | exit 0, 185 files, 1 warning |
| Diff against parent | – | 21 files, +2,054 −69 |

Source: the throwaway-worktree measurement described in [`definition.md`](definition.md) §3.

## 6. Test Run 11 on case 2 (`tr11c2`): Shinobu B with H3

Report: [`test_runs/case-2-test-2/CASE_2_TEST_2.md`](test_runs/case-2-test-2/CASE_2_TEST_2.md). This run used the H3 rules (plan and red merged in one sheep), `claude-sonnet-5-5` in Claude Code, on 2026-12-14. The start prompt still asked for the full spec plus Scenarios, so it tested only the merge, not the thin spec.

| | TR11C2 B (H3) | TR7 B |
|---|---|---|
| Cost / active time | $2.57 / 14.3 min | $2.97 / 14.4 min |
| Sheep · handbacks · review rounds | 6 · 1 ($0.20, 1.6 min) · 1 | 7 · 1 ($0.28, 2.4 min) · 1 |
| Feature · tests | +540 −32, 12 files · +730 −1, 4 files (8 cases) | +501 −26, 11 files · +1,119 −11, 4 files (9 cases) |
| `test:all` ×2 · `check` · `typecheck` | green ×2 · 1 old warning · clean | green ×2 · clean · clean |
| Probes | all (9/9 + P7/P9 migration) | all (12/12) |
| Malformed `PUT /api/therapist` body (not scored) | 200, name wiped | 200, name wiped |
| Breaks (of 15) | not run | 14 |
| LLM judge, CQ · Read · Overall (Neon, blind, 2026-12-14) | 3.5 · 4.0 · 3.8 | 3.5 · 3.5 · 3.5 (re-test; recorded 3.0) |
