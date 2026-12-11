# Stage 4 — Test & Improve: Next Steps

Date: 2026-12-08  
Parent roadmap: [`../SHINOBU_NEXT_STEPS.md`](../../docs/SHINOBU_NEXT_STEPS.md)

## Evidence Base

| Run | Report | Analysis |
| --- | --- | --- |
| Test Run 1 (`jung` 2.13 `patient-list-sort`, A/B vs direct session) | [`TEST_RUN_1.md`](test_runs/test-run-1/TEST_RUN_1.md) | [`TEST_RUN_1_ANALYSIS.md`](test_runs/test-run-1/TEST_RUN_1_ANALYSIS.md) |
| Test Run 2 (`jung` 2.12 `analysis-queue-new`, full run to `main`) | [`TEST_RUN_2.md`](test_runs/test-run-2/TEST_RUN_2.md) | [`TEST_RUN_2_ANALYSIS.md`](test_runs/test-run-2/TEST_RUN_2_ANALYSIS.md) |

---

## Stage 4 Completion Criteria

Stage 4 is complete **only** when a fresh A/B benchmark run (same task, same repo, same model — using Test Run 1 as the comparison baseline) meets all three criteria:

1. **Code quality improved (vs Test Run 1):**
   - Equal or better than a direct session on backend, UI, accessibility, and tests.
   - Intact API contracts (no unintended caller regressions), clean lint and typecheck with no new suppressions (`biome-ignore`, `eslint-disable`), real entry-point tests, green `main` after merge, and **0% outside-agent rescue**.
2. **Active time reduced by at least 50% (target: 75–90%):**
   - Test Run 1 baseline: **≈36.0 min** active time.
   - Minimum bar (50% drop): **≤ 18.0 min**.
   - Target (75–90% drop): **3.6 – 9.0 min** (comparable to Test Run 1's 3.7 min direct session).
3. **Pipeline money/cost less than a non-pipeline run:**
   - Total spend on the pipeline itself must be **less than running the same task directly without the pipeline** (Test Run 1 reference: direct session = **\$0.64**, Shinobu pipeline = **\$10.27**).

---

## Step-by-Step Improvement Plan

Each step solves **one specific problem** surfaced by Test Run 1 and Test Run 2.

### Cost & Speed Foundation

#### Step 1 — Replace `sheep-status` LLM subagent with direct script calls
- **Problem:** `sheep-status` spawns an LLM subagent solely to run `update-status.py`. Across TR1 (16 spawns, \$1.28 / 12%) and TR2 (18 spawns, \$1.52 / 9%), mechanical bookkeeping cost as much as implementing the feature.
- **Solution:** Allow `shinobu` to invoke `update-status.py` directly via shell (matching `loop.py`'s `_write_status()`), removing `sheep-status` from the hot path.
- **Target criteria:** Cost, Time.

#### Step 2 — Eliminate per-scenario cold starts in `loop.py`
- **Problem:** `loop.py run` spawns a fresh headless CLI process (`claude -p`) for every single `red` and `green` step (18 cold starts in TR1, 20 in TR2), paying 20–50k cache-write tokens each time (20× the direct session).
- **Solution:** Reuse a persistent CLI session across scenarios in `loop.py run` (e.g. `--resume <session_id>`, or one session for `red` and one for `green`) and support a batched mode for small tasks.
- **Target criteria:** Cost (largest lever), Time (largest lever).

#### Step 3 — Introduce a Light Track for small tasks
- **Problem:** Even without waste, a 14-step multi-agent pipeline carries fixed overhead that exceeds a 3.7 min / \$0.64 direct session on small features (< ~150 LOC).
- **Solution:** Add a Light Track (`start → design → implement+test → review → sync/integrate`) for small, well-scoped tasks so small tasks can beat a direct session on both time (75–90% reduction) and cost, reserving the full scenario-by-scenario loop for larger or higher-risk features.
- **Target criteria:** Cost (required to beat non-pipeline spend), Time (required for 75–90% drop).

---

### Code Quality & Architecture

#### Step 4 — Add a brief Design step before the first `red`
- **Problem:** Both runs failed architecturally (2 for 2): `spec-maker` forbids *how*, `green` makes the smallest local change per case, and `green-refactor` freezes behavior. TR1 broke `/api/patients` order for `Inbox.tsx`; TR2 left Inbox assign unqueued and broke retry, forcing outside agents to rewrite ~75% of tracked lines.
- **Solution:** Before the first `red`, inspect the codebase and write a short `design.md` (15–30 lines: module ownership, API contracts, affected callers/tests, UI & a11y pattern, DB/index impact). Pass `design.md` and the full `scenarios.json` list to `red`, `green`, and `green-refactor`.
- **Target criteria:** Code Quality, Time (eliminates rework loops).

#### Step 5 — Enforce spec-to-scenario coverage before entering the loop
- **Problem:** `scenario-maker` silently omitted spec requirements in TR2 (2 of 4 recovery triggers, `queue-requires-patient`, shared-queue assign), which weren't caught until late review or outside agents.
- **Solution:** Require every spec requirement ID to map to at least one scenario in `scenarios.json` before `loop.py run` starts, and verify that mapping in `review-execution`.
- **Target criteria:** Code Quality.

#### Step 6 — Run `run_all` + lint/typecheck (`check`) inside the build loop with 1 flake retry
- **Problem:** `red` and `green` only run `run_one`, hiding contract-breaking regressions (TR2: 19 broken backend tests + cross-case retry bug) and lint errors (TR1: Biome failure at `sync`) until steps that cannot fix them.
- **Solution:** Add an optional `check` (lint + typecheck) command to `shinobu-workspace.yaml` under `test:`. Run `run_all` + `check` (with 1 automatic flake retry) at the end of `loop.py run` and feed any failures back to `green` rather than stopping the pipeline.
- **Target criteria:** Code Quality, Time, Cost.

#### Step 7 — Add `loop.py reopen <case-id>` for done cases that fail in the full run
- **Problem:** When a `done: true` scenario fails in a full run (TR2 stop 9), `loop.py` has no path to re-run `green` on it, forcing an ad-hoc sheep outside the pipeline.
- **Solution:** Add `loop.py reopen <case-id>` to mark a case pending again and invoke `green` with the failing full-run output.
- **Target criteria:** Code Quality, Time.

#### Step 8 — Enforce real entry points and user-visible assertions in `red` and `review`
- **Problem:** Stand-in tests passed broken UX in both runs: `aria-checked` passed on an invisible control (TR1); `PatientDetail` with a no-op `onSessionUploaded` hid navigation across 3 reviews (TR2); a bare-name mock leaked real port 8008 (TR2).
- **Solution:** Require `red-implementation` to test through real app entry points (`App`, real module paths), assert visible state for visual clauses, and confirm mocks bind. Require `review-execution` to block unjustified lint suppressions (`biome-ignore`, `eslint-disable`) and verify user-visible behavior.
- **Target criteria:** Code Quality.

#### Step 9 — Gate `integrate` on post-merge `run_all` and a fresh `review`
- **Problem:** In TR2, outside edits and `sync`'s merge of `origin/main` landed after Review 3 with no test re-run, pushing a red `main` (`tests/referral-partners.test.tsx` failed 2/2).
- **Solution:** Run `run_all` after `sync` merges `origin/<base_branch>`, and require a fresh `review` whenever the tree hash at acceptance/sync differs from the tree hash at the last passing review.
- **Target criteria:** Code Quality.

---

### Friction, Stops & Hygiene

#### Step 10 — Scope refactor test gates and allow 1 flake retry
- **Problem:** `green-refactor` and `red-refactor` run `run_all` with "no retry, stop on any failure", causing 4 avoidable stops across TR1 (`app-load` timeouts) and TR2 (`openDb` race + 19 regressions).
- **Solution:** Scope refactors to the task's test file + `check` (since `loop.py` and `review` cover `run_all`) and allow 1 automatic retry on flake/timeout before returning `open_questions`.
- **Target criteria:** Time, Cost.

#### Step 11 — Make `spec-maker` default-first
- **Problem:** Stopping on obvious, reversible product defaults caused 3 avoidable user questions in TR1 (whereas TR2's spec took sensible defaults with 0 questions).
- **Solution:** Update `spec-maker` to choose sensible, reversible defaults, document them in `assumptions`, and stop with `open_questions` only on genuinely ambiguous or irreversible product forks.
- **Target criteria:** Time, Cost.

#### Step 12 — Verify external claims before re-spawning & streamline sync consent
- **Problem:** Passing "tests fixed" unverified wasted a `red-refactor` spawn (TR2 stop 5), and separate consent for the archive sync + refusing parent-collected consent added 2 extra round trips (TR2 stops 10–11).
- **Solution:** Check `git status` / `git log` (and a quick test check) before resuming on an external-fix claim; let the archive commit ride on the first sync consent and accept parent-collected consent when it explicitly names the side effect.
- **Target criteria:** Time, Cost.

#### Step 13 — Preserve archive records and sync task status on `main`
- **Problem:** `task-archive` deletes the spec and loses review verdicts/outside work (TR2); nothing checks if a task is already Done on `main` before building (TR1 duplicated shipped work) or marks it Done at `integrate` (TR2 still says "Not started").
- **Solution:** Copy (never delete) the spec into `docs/archive/<slug>/`, write review verdicts to `current-task/`, check `origin/<base_branch>` task status before `loop.py run` and `sync`, and mark the task Done at `integrate`.
- **Target criteria:** Code Quality, Time, Cost.

---

### Validation Gate

#### Step 14 — Run Test Run 3 (A/B benchmark against direct session)
- **Problem:** Improvements are unverified until measured under the same controlled conditions as Test Run 1.
- **Solution:** Run Shinobu and a direct session (same model, same repo, same task) on a comparable task, save `TEST_RUN_3.md` and `TEST_RUN_3_ANALYSIS.md` in `docs/TEST_RUNS/`, and check all three Stage 4 completion criteria.
- **Target criteria:** Quality, Time, Cost (exit gate for Stage 4).
