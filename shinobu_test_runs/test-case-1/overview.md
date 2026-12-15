# Test case 1: overview

Numbers only, each copied from a report in [`test_runs/`](test_runs/). "–" means the report did not measure it. Costs are Sonnet 5.5 list-price equivalents, not plan billing. Active time is in minutes. The verdict labels are the user's own, quoted in [`definition.md`](definition.md) §6.

Source key: **R1** [Test Run 1](test_runs/case-1-test-1/CASE_1_TEST_1.md) §1, §4 · **R2** [Test Run 2](test_runs/case-1-test-2/CASE_1_TEST_2.md) §1, §3, §4 · **R3** [Test Run 3](test_runs/case-1-test-3/CASE_1_TEST_3.md) §1, §3, §4 · **R4** [Test Run 4](test_runs/case-1-test-4/CASE_1_TEST_4.md) §1, §3, §4 · **R5** [Test Run 5](test_runs/case-1-test-5/CASE_1_TEST_5.md) §1, §4.

## 1. Test Run 1: a different task (2.13 patient-list-sort). Not comparable with section 2.

| | Direct | Shinobu 1.0 |
|---|---|---|
| Source | R1 | R1 |
| Cost | $0.64 | $10.27 |
| Active time (min) | 3.7 | ≈36 |
| API calls | 32 | 390 |
| Transcripts | 1 | 62 |
| Sheep spawned | 0 | 32 sheep, plus 10 Shinobu runs and 18 `loop.py` sheep |
| Stops | 0 questions | 10 interruptions (9 avoidable); 8 questions in 6 prompts |
| User messages | 5 | 7, plus a side session |
| Rework loops | 1 | 4 |
| Scenarios | – | 9 cases |
| Feature lines | +66 −11 | +52 −4 |
| Test lines | +222 (8 cases) | +488 (9 cases) |
| Deliberate breaks caught | – | – |
| `pnpm test:all` | – | – |
| LLM judge — Code Quality (1–5) | 5.0 | 2.5 |
| LLM judge — Readability (1–5) | 4.5 | 3.5 |
| LLM judge — Overall (1–5) | 4.8 | 3.0 |
| Label | "a fail" | "a fail" |

## 2. Test Runs 2 to 4: task 2.12 analysis-queue

TR4 B is shown four ways, as its report does. **Raw** is what ran. **Adjusted** replaces its start and plan ($0.35, 0.8 min, because a finished plan was supplied) with Test Run 3 B's ($0.54, 1.6 min). **Fix** is the two fix rounds the user asked for after the first review pass; **without fix** is the like-for-like figure against Test Run 3.

| | TR2 Shinobu 1.0 | TR3 Direct | TR3 A | TR3 B | TR4 B raw, without fix | TR4 B raw, with fix | TR4 B adjusted, without fix | TR4 B adjusted, with fix |
|---|---|---|---|---|---|---|---|---|
| Source | R2 (R3 §4.4 for $15.97) | R3 | R3 | R3 | R4 | R4 | R4 | R4 |
| Cost | $17.43 ($15.97 without sync, archive, integrate) | $0.95 | $2.28 | $3.97 | $3.09 | $3.45 | $3.28 | $3.64 |
| Cost vs Direct (as reported) | – | 1× | 2.4× | 4.2× | 3.3× | 3.6× | 3.5× | 3.8× |
| Active time (min) | ≈57.2 (≈54 without sync, archive, integrate) | 3.9 | 10.1 | 19.9 | 15.1 | 18.3 | 15.9 | 19.1 |
| Wall time | 19 h 12 min | 3.9 min | 10.1 min | 34.6 min (14.7 waiting for the user) | – | – | – | – |
| API calls | 597 | 33 | 93 | 156 | 122 | 141 | – | – |
| Transcripts | 75 | 1 | 4 | 8 | – | – | – | – |
| Sheep spawned | 53 subagents plus 20 `loop.py` processes | 0 | 3 | 7 | 7 | 8 | – | – |
| Tokens, all kinds | – | 3.4 M | 9.1 M | 14.4 M | – | – | – | – |
| Output tokens | 298,120 | 21,896 | 63,729 | 111,717 | – | – | – | – |
| Stops | 11 (9 avoidable) | 0 | 0 | 1 (avoidable) | 1 | 2 | 1 | 2 |
| Questions to the user mid-run | 10 | 0 | 0 | 2, in one prompt | 0 | 0 | 0 | 0 |
| Waiting for the user mid-run | – | 0 | 0 | 14.7 min | 0 (1.5 min idle at the stop, excluded) | 0 (1.5 and 7.4 min idle at the two stops, excluded) | 0 | 0 |
| Rework loops | 7 | 0 | 0 | 1 | – | – | – | – |
| Scenarios | 10 cases | 6 new cases | 24 | 29 | 8 | 8 | 8 | 8 |
| Feature lines | +181 −43, 7 files | +213 −29, 8 files | +228 −32, 9 files | +261 −46, 10 files | – | +262 −44, 10 files | – | – |
| Test and helper lines | +1,198 −134, 18 files | +276 −29, 14 files | +1,170 −138, 18 files | +1,446 −121, 19 files | – | +1,061 −129, 19 files | – | – |
| Existing test files changed | – | – | – | – | – | 15 test files and 2 helpers (+226 −129) | – | – |
| Deliberate breaks caught | – | 8 of 15 | 13 of 13 | 12 of 15 | – | 12 of 15 | – | – |
| Probe failures, of 19 | – | 6 | 6 | 7 | 7 | 5 | – | – |
| `pnpm test:all` | red on merged `main` (`test:task` 89 of 90) | red (1 failure; 79 of 80 task tests) | green (104 task tests) | green (109 task tests) | red (1 test) | red (1 test) | – | – |
| `pnpm check` / `pnpm typecheck` | Biome clean / passes | clean / clean | clean (1 new warning) / clean | clean / clean | – | – | – | – |
| Task tests pass while port 8008 is occupied | – | yes | no | no | – | yes (port 8008 no longer opened) | – | – |
| Work done outside the pipeline | 27% of cost ($4.64) | – | none | none | none | Shinobu edited code and wrote one test, at the user's request | – | – |
| LLM judge — Code Quality (1–5) | 3.0 | 4.0 | 4.0 | 3.5 | – | 4.5 | – | – |
| LLM judge — Readability (1–5) | 3.5 | 4.0 | 3.5 | 4.0 | – | 4.0 | – | – |
| LLM judge — Overall (1–5) | 3.3 | 4.0 | 3.8 | 3.8 | – | 4.3 | – | – |
| Label | "a fail on everything" | "a big improvement from test run 1 and 2" (Test Run 3 as a whole) | same | same | "Keep improving B" | same | – | – |

Notes on this table:
- TR3's sunk cost from two aborted first attempts at A and B, not in any column: $4.69 ([R3 §2](test_runs/case-1-test-3/CASE_1_TEST_3.md)).
- TR3 B's start and plan add up to $0.55 in R3 §4.1 ($0.21 + $0.34) and appear as $0.54 in R4 §4.1. R4's adjusted figures use $0.54.
- R4 gives $3.28 and $3.64 as the adjusted totals; the gathered data's $3.29 and $3.65 add rounded parts and are not used.
- For TR4 B, R4 measures the code, the suites, the breaks and the line counts only on the final worktree, which includes the fix rounds; those cells are therefore blank in the "without fix" columns.
- "Stops" for TR4 B without the fix is the first stop (after the first review pass); the second came after fix 1.

## 3. Cost and active time by phase, task 2.12

Each cell is active minutes · cost.

| Phase | TR3 Direct | TR3 A | TR3 B | TR4 B (raw) |
|---|---|---|---|---|
| Source | R3 §4.1 | R3 §4.1 | R3 §4.1, R4 §4.1 | R4 §4.1 |
| Start, read, settle spec | 0.6 · $0.31 | 0.6 · $0.23 | 0.5 · $0.21 | – |
| Plan | – | 0.9 · $0.26 | 1.1 · $0.34 | – |
| Start and plan (plan supplied in TR4) | – | – | 1.6 · $0.54 | 0.8 · $0.35 |
| Feature code (Direct), build (A), green (B) | 0.5 · $0.08 | 7.0 · $1.54 (build, tests included) | 3.0 · $0.57 | 2.4 · $0.52 |
| Tests (Direct), red (B) | 2.5 · $0.49 | (in build) | 8.9 · $1.82 | 7.6 · $1.51 |
| Rework: red again | – | – | 3.2 · $0.47 | 1.2 · $0.19 |
| Rework: green again | – | – | 0.9 · $0.11 | 0.9 · $0.11 |
| Refactor | – | (in build) | 0.9 · $0.17 | 1.2 · $0.22 |
| Review and report | – | 1.6 · $0.25 | 1.5 · $0.30 | 1.0 · $0.19 |
| Docs row, commit, push, report | 0.2 · $0.06 | – | – | – |
| Total without fix | 3.9 · $0.95 | 10.1 · $2.28 | 19.9 · $3.97 | 15.1 · $3.09 |
| Fix 1, re-review, fix 2 | – | – | – | 3.1 · $0.36 |
| Total with fix | – | – | – | 18.3 · $3.45 |
| Red including its rework | – | – | 12.1 · $2.29 | 8.8 · $1.70 |

The last row is as re-measured in R4 §6; R3 §4.2 lists TR3 B's two red spawns at $2.19.

### Red's first run in TR4 B, by what it did (R4 §4.2)

| What red did | Time (s) | Output tokens |
|---|---:|---:|
| Read and plan | 107 | 12,866 |
| Write the 8 scenarios' test file | 60 | 13,045 |
| Update the existing test and helper files (17) | 219 | 21,965 |
| Run tests, log, report | 74 | 2,018 |
| Whole first red | 451 | 49,894 |

## 4. Fixed measures against the Stage 4 criteria (R3 §4.4, from [`NEXT_STEPS.md`](NEXT_STEPS.md))

| Criterion | Bar | TR3 A | TR3 B |
|---|---|---|---|
| Active time | at most 18 min (target 3.6–9) | 10.1 | 19.9 |
| Cost | below Direct ($0.95) | $2.28 | $3.97 |

TR4 B against the same bars: 15.1 min and $3.09 without the fix; 18.3 min and $3.45 with it (R4 §1, §4.1). The Stage 4 table was not redone in R4.

## 5. Test Run 5: task 2.12, A and B with a supplied plan (R5 §1, §4)

Compare on the "without start and plan" rows: both runs were handed a finished plan.

| | TR5 A | TR3 A | TR5 B | TR4 B (up to first pass) |
|---|---:|---:|---:|---:|
| Cost, without start and plan | $1.44 | $1.79 | $3.30 | $2.74 |
| Active time, without start and plan (min) | 9.1 | 8.6 | 25.7 | 14.3 |
| Cost, whole run | $1.85 | $2.28 | $3.56 | $3.09 |
| Active time, whole run (min) | 9.9 | 10.1 | 26.5 | 15.1 |
| API calls | 68 | 93 | 151 | 122 |
| Sheep spawned | 3 | 3 | 11 | 7 |
| Output tokens | 50,181 | 63,729 | 91,152 | – |
| Review rounds to pass | 1 | 1 | 2 | 1 |
| Stops / questions mid-run | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 |
| Scenarios | 8 | 24 | 8 | 8 |
| Feature lines | +294 −39, 10 files | +228 −32, 9 files | +204 −38, 9 files | – |
| Test and helper lines | +838 −101, 17 files | +1,170 −138, 18 files | +1,016 −118, 18 files | – |
| Deliberate breaks caught | 13 of 15 | 13 of 13 | 12 of 15 | 12 of 15 (after fix rounds) |
| Probe failures, of 19 | 5 | 6 | 6 | 7 |
| `pnpm test:all` | green | green | green | red (1 test) |
| LLM judge — Code Quality (1–5) | 4.0 | 4.0 | 4.0 | 4.5 (after fix rounds) |
| LLM judge — Readability (1–5) | 4.5 | 3.5 | 3.0 | 4.0 (after fix rounds) |
| LLM judge — Overall (1–5) | 4.3 | 3.8 | 3.5 | 4.3 (after fix rounds) |
| Label | A or B not decided yet | "a big improvement" (Test Run 3 as a whole) | A or B not decided yet | "Keep improving B" |

A's build sheep skipped test-first and refactor, so TR5 A did not run as designed (R5 §6).

## 6. Test Run 6: task 2.12, B only, after changing red and green ([R6](test_runs/case-1-test-6/CASE_1_TEST_6.md) §1)

| | TR6 B | TR5 B | TR4 B (first pass) |
|---|---:|---:|---:|
| Cost, without start and plan | $2.51 | $3.30 | $2.74 |
| Active time, without start and plan (min) | 16.2 | 25.7 | 14.3 |
| Cost / active time, whole run | $2.88 / 17.1 | $3.56 / 26.5 | $3.09 / 15.1 |
| API calls | 127 | 151 | 122 |
| Sheep / review rounds | 7 / 1 | 11 / 2 | 7 / 1 |
| Scenarios | 7 | 8 | 8 |
| Deliberate breaks caught, of 15 | 13 | 12 | 12 |
| Probe failures, of 19 | 7 | 6 | 7 |
| `pnpm test:all` | green | green | red (1 test) |
| LLM judge — Code Quality (1–5) | 3.5 | 4.0 | 4.5 (after fix rounds) |
| LLM judge — Readability (1–5) | 4.0 | 3.0 | 4.0 (after fix rounds) |
| LLM judge — Overall (1–5) | 3.8 | 3.5 | 4.3 (after fix rounds) |
| Label | TODO: ask the user | A or B not decided yet | "Keep improving B" |

**Short-plan red replay** ([write-up](test_runs/case-1-test-6/SHORT_PLAN_REPLAY.md)): this replay ran red alone from Run 6's `plan: done` with a short plan (overview and Gherkin scenarios, no file list) written by hand. Red missed 3 old test files instead of 7 and broke 1 new case instead of 3. It wrote 15 cases instead of 7, took 6.2 min and cost $1.29 (cost not comparable with app runs). That led to the plan format with a `Tests to update` line per scenario.

## 7. Test Run 8: task 2.12, B only, with the short plan format ([R8](test_runs/case-1-test-7/CASE_1_TEST_7.md) §1)

(Test Run 7 is test case 2.)

| | TR8 B | TR6 B |
|---|---:|---:|
| Cost, without start and plan | $2.64 | $2.51 |
| Active time, without start and plan (min) | 13.6 | 16.2 |
| Cost / active time, whole run | $3.09 / 14.5 | $2.88 / 17.1 |
| API calls | 107 | 127 |
| Sheep / review rounds | 7 / 1 | 7 / 1 |
| Scenarios | 8 | 7 |
| Old test files red missed | 1 | 7 |
| Handback cost / time | $0.24 / 1.5 min | $0.60 / 4.8 min |
| Deliberate breaks caught, of 15 | 12 | 13 |
| Probe failures, of 19 | 5 | 7 |
| `pnpm test:all` | green | green |
| LLM judge — Code Quality (1–5) | 4.0 | 3.5 |
| LLM judge — Readability (1–5) | 4.0 | 4.0 |
| LLM judge — Overall (1–5) | 4.0 | 3.8 |
| Label | "This run is good enough, I think." | TODO: ask the user |


## 8. Test Run 9: task 2.12, B only, with the new `red` and task-format rules ([R9](test_runs/case-1-test-8/CASE_1_TEST_8.md) §1)

| | TR9 B | TR8 B |
|---|---:|---:|
| Cost, without start and plan | $3.28 | $2.64 |
| Active time, without start and plan (min) | 17.9 | 13.6 |
| Cost / active time, whole run | $3.72 / 18.8 | $3.09 / 14.5 |
| API calls | 127 | 107 |
| Sheep / review rounds | 7 / 1 | 7 / 1 |
| Scenarios / red's cases | 8 / 31 | 8 / 8 |
| Old test files red missed | 1 (`ui/src/App.test.tsx`) | 1 (`tests/referral-partners.test.tsx`) |
| Handback cost / time | $0.30 / 2.6 min | $0.24 / 1.5 min |
| `sleep` waits in the task test file / longest `it` (lines) | 0 / 32 | 4 / 110 |
| Deliberate breaks caught, of 15 | 13 | 12 |
| Probe failures, of 18 (P8 not counted) | 6 | 5 |
| `pnpm test:all` | green | green |
| LLM judge — Code Quality (1–5) | 4.0 | 4.0 |
| LLM judge — Readability (1–5) | 4.0 | 4.0 |
| LLM judge — Test Clarity & Maintainability (1–5) | 3 | 3 |
| LLM judge — Overall (1–5) | 4.0 | 4.0 |
| Label | "Not better and cost more money" | "This run is good enough, I think." |

Success bar vs TR8 B: Test Clarity ≥ 4 (3: not met), Overall ≥ 4.3 (4.0: not met), no `sleep` waits (met), no old test file missed (1 missed: not met). The new rules changed the test file's shape, and the judge noticed, but its score did not move. Red cost $0.57 more, mostly for writing 31 cases instead of 8.

## 9. Test Run 10: task 2.12, B only, with `refactor` skill v2 (Phase 1) ([R10](test_runs/case-1-test-9/CASE_1_TEST_9.md) §1)

| | TR10 B | TR9 B | TR8 B |
|---|---:|---:|---:|
| Cost, without start and plan | $2.23 | $3.28 | $2.64 |
| Active time, without start and plan (min) | 12.9 | 17.9 | 13.6 |
| Cost / active time, whole run | $2.55 / 13.7 | $3.72 / 18.8 | $3.09 / 14.5 |
| API calls | 103 | 127 | 107 |
| Sheep / review rounds | 5 / 1 | 7 / 1 | 7 / 1 |
| Scenarios / red's cases | 8 / 9 | 8 / 31 | 8 / 8 |
| Old test files red missed | 0 | 1 (`ui/src/App.test.tsx`) | 1 (`tests/referral-partners.test.tsx`) |
| Handback cost / time | $0.00 / 0.0 min | $0.30 / 2.6 min | $0.24 / 1.5 min |
| Refactor phase cost / time | $0.17 / 1.4 min ($0.14 sheep) | $0.17 / – | $0.19 / ~1.1 min |
| `sleep` waits in the task test file / longest `it` (lines) | 0 / 75 | 0 / 32 | 4 / 110 |
| Deliberate breaks caught, of 15 | 13 | 13 | 12 |
| Probe failures, of 18 (P8 not counted) | 7 | 6 | 5 |
| `pnpm test:all` | green ×2 | green ×2 | green |
| LLM judge — Code Quality (1–5) | 4.5 | 4.0 | 4.0 |
| LLM judge — Readability (1–5) | 4.0 | 4.0 | 4.0 |
| LLM judge — Test Clarity & Maintainability (1–5) | 3 | 4 | 3 |
| LLM judge — Overall (1–5) | 4.3 | 4.0 | 4.0 |
| Label | "Great, we will keep this change then" | "Not better and cost more money" | "This run is good enough, I think." |

Decision gate vs TR9 B: Overall ≥ +0.3 (+0.3: met), Code Quality ≥ 4.5 (4.5: met), 0 regressions (met: `test:all` ×2 green, 13/15 breaks), refactor cost ≤ $0.35 ($0.14 sheep / $0.17 phase: met). `refactor` v2 produced a full 8-item Smell Audit and removed two dead-code smells (`stopAnalysisQueue` + `stopped` flag; unused `POLL_INTERVAL_MS` export). Attribution caveat: `green` also wrote cleaner code in TR10 B (`usePolling.ts`, SQL in `db.ts`, separate `retryError`), and `a3245f7` reverted `red` from 31 cases back to 9.
