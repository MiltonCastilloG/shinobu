# Analysis & Improvement Plan: Test Run 2 (`analysis-queue-new`)

Date: 2026-12-08  
Source report: [`docs/TEST_RUNS/TEST_RUN_2.md`](./CASE_1_TEST_2.md)  
Previous: [`docs/TEST_RUNS/TEST_RUN_1_ANALYSIS.md`](../case-1-test-1/CASE_1_TEST_1_ANALYSIS.md)

---

## 1. Executive Summary

Test Run 2 was Shinobu's first run to reach `main`: jung 2.12, an in-process analysis queue with crash recovery and a Retry button. There is no direct-session baseline, so this run is measured against itself: what the pipeline built, and what other agents had to add before it could ship.

**Human verdict (2026-12-08): fail on everything, code quality included.** The code improved only because an Opus agent outside the pipeline stepped in. The bar this sets for every proposal below: **the pipeline must not cost more than the work itself, and must deliver at least the quality of doing the work directly.** A change that doesn't move Shinobu toward that bar isn't worth building.

| Metric | Test Run 2 (2.12) | *Test Run 1 pipeline (2.13), ref.* |
|---|---:|---:|
| Outcome | Merged and pushed; **`main` red after the merge** | *Stuck at sync, conflicts* |
| Active time | ≈57 min | *≈36 min* |
| Cost | $17.43 | *$10.27* |
| Cost of work outside the pipeline | $4.64 (27%) | *–* |
| Cold starts / API calls | 75 / 597 | *62 / 390* |
| Questions to the user | 10 prompts + 2 plain consents | *8 in 6 prompts* |
| Stops (avoidable) | 11 (9) | *11 (9)* |
| Pipeline's share of the final tracked diff | ≈25% of lines; 7 of 25 files | *–* |

**Core diagnosis.** The same structure that failed Test Run 1 failed here, and one layer deeper. Red and green see one case at a time, so the task's change to an async contract broke 19 existing tests and nothing in the loop noticed. The refactors, which do run the full suite, may only stop, not fix, so each regression became a question to the user. Review compares the diff with the scenarios, not with the product, so it passed an upload confirmation that no user could see. And nothing re-checks the tree after the last outside change or after the merge of `main`, so a red `main` was pushed. The pipeline reached `main` because the parent agent, an ad-hoc green sheep and an Opus agent did the design and repair work it has no step for.

---

## 2. Systemic Failure Modes (Mapped to Shinobu's Architecture)

### 2.1 One-case gates miss contract changes
- **Where:** `workflow-runtime/skills/shinobu/scripts/loop.py` (`next` hands red and green `run_one`), `workflow-runtime/skills/green-implementation/SKILL.md`.
- **What broke:** 2.12 made analysis asynchronous. Every existing backend functional test that expected `complete` right after an upload now saw `pending`. 19 tests in 9 files failed, and no red or green step ran them. The retry bug (re-queue everything) also passed its own case and broke the next one.
- **Why it cost so much:** the failures surfaced only in the refactors' `run_all`, where the skills say "Do not retry … is a question". Three of the run's stops (3, 5, 8) and two outside interventions trace back to this.
- **Relation to Test Run 1:** TR1 asked for a *narrower* refactor gate (§2.4 there). This run shows the opposite need as well: a *wider* gate earlier, inside the loop, where a sheep is allowed to fix what it finds.

### 2.2 No design step (again)
- **Where:** `spec-maker` (forbids *how*), `green-implementation` ("smallest change"), `green-refactor` (behaviour frozen).
- **What broke:** green built upload's queue, then gave Inbox assign its own unqueued `void analyzeSession`, then made retry call `recoverPendingAnalyses()`. The task's central idea, *one* queue, was never built by the pipeline. The parent agent moved assign onto it; the Opus agent gave it one entry point in its own module.
- **Relation to Test Run 1:** identical to TR1 §2.1. This is now two runs out of two.

### 2.3 Tests and review check stand-ins
- **Where:** `red-implementation`, `review-execution`.
- **What broke:**
  - The upload case rendered `PatientDetail` with a no-op `onSessionUploaded`, while the real `App` navigated away on that callback. Three reviews passed it.
  - The server-start case mocked `@hono/node-server` by a name that doesn't resolve from the workspace root, so it opened a real port on every run.
  - Review 1 wrote that the code "matches the spec" with two of four recovery triggers built.
- **Relation to Test Run 1:** TR1 §2.3 (`aria-checked` for "visibly selected"). Same pattern, different surface.

### 2.4 Spec-to-scenario coverage is never checked
- **Where:** `scenario-maker`, `review-execution`.
- **What broke:** the spec named 4 recovery triggers and the first scenarios covered 2. `queue-requires-patient` and "assign uses the same queue" got none. Review found one trigger on its second pass; an Opus agent found the last one.

### 2.5 The loop can't reopen a case
- **Where:** `loop.py` (`_first_pending`, `remaining`), `.agents/agents/shinobu.md` (only `loop.py run` starts red/green).
- **What broke:** a done case that failed in the full run had no way back into green. Shinobu correctly refused to improvise, and the fix went to an ad-hoc sheep outside the pipeline, with no status record.

### 2.6 Nothing re-checks after the last change
- **Where:** `workflow-runtime/skills/sync-task/SKILL.md` (commit, merge `main`, push; no test run), `integrate-task`, Shinobu's acceptance step.
- **What broke:** after review 3 passed, the Opus refactor, the UI fix, the gap fixes and a merge of `origin/main` (bringing in another task's billing tests) all landed. Sync committed and integrate pushed with no review and no suite run. A billing task test from `main` now fails 2 of 2 because it doesn't wait for the queue.

### 2.7 Records are lost by design
- **Where:** `workflow-runtime/skills/task-archive/SKILL.md` step 6 ("delete `artifacts.spec` from the worktree").
- **What broke:** the spec exists in no file, only in a transcript. Review verdicts were never written to disk. The archive report credits work to red/green that outside agents did, and records none of the outside work.

### 2.8 Claims are relayed unverified; consent is strict where it can't help
- **Where:** `.agents/agents/shinobu.md` (resume handling, consent rule).
- **What broke:** "Tests fixed, try again" was passed to red-refactor twice. Nothing had changed: the user's side session had made a different fix. Meanwhile the consent rule refused a yes the parent collected through its own sync question, and asked again for the archive commit.

### 2.9 Carried over from Test Run 1, unchanged
- **Status spawns:** 18 `sheep-status` runs, $1.52 (9%). TR1 §2.2.
- **Flake handling:** stop 2 was a one-off `openDb` race in jung's tests; one retry would have passed. TR1 §2.4.
- **Task source:** 2.12 still says "Not started" on `main`. TR1 §2.5.

---

## 3. Prioritized Improvement Plan

### Tier 1 — Stop shipping red; stop avoidable stops
1. **Run `run_all` after the last green and after sync's merge of `main`.** Regressions go back to green (with the failing tests as its target), not to the user. Retry once before calling anything red. *Fixes 2.1, 2.6; stops 2, 3, 5, 8; the red `main`.*
2. **Re-review when the tree changed after the last review.** Shinobu compares the tree hash at review with the tree at acceptance. *Fixes 2.6.*
3. **Verify before resuming on a claim.** On "fixed elsewhere", check `git status`, `git log` and one `run_all` before spawning. *Fixes 2.8; stop 5.*
4. **Keep the spec and the verdicts.** Archive copies the spec instead of deleting it, and review writes its verdict to `current-task/`. *Fixes 2.7.*

### Tier 2 — Quality
5. **A design note before red:** which modules own the change, which callers' contracts change, which existing tests will break. Green builds toward it. *Fixes 2.2. Same as TR1 Tier 2.*
6. **A coverage map from spec requirement ids to scenarios,** checked before red and by review. *Fixes 2.4.*
7. **Red must test through the real entry point** (render `App`, import the real module) and show a mock applies. Review checks one user-visible path by hand or by a smoke test. *Fixes 2.3.*
8. **`loop.py reopen <case-id>`:** mark a case pending and run green with `run_all` for it. *Fixes 2.5.*

### Tier 3 — Cost and friction
9. Status writes as a script call, not a sheep. *TR1 Tier 1.*
10. Consent: accept a yes the parent collected in its own question, if the question named the side effect; let the archive commit ride on the first sync's yes. *Stops 10–11.*
11. Integrate marks the task Done in the task source. *2.9.*

---

## 4. Recommended Next Steps (Execution Order)

1. Fix jung's `main`: make `tests/referral-partners.test.tsx` wait for the queue (`settleAnalyses()`), then run `pnpm test:all`.
2. Run close for `project-jung:3`, then mark 2.12 Done in `docs/TASKS_02.md`.
3. Implement Tier 1 items 1–4 in Shinobu. They are small and remove the most cost in both runs.
4. Re-run the TR1 comparison (Shinobu against a direct session) on the next small jung task, as TR1 §7 #8 proposed.
5. Then take on the design step (item 5), which both runs point to as the largest structural gap.
