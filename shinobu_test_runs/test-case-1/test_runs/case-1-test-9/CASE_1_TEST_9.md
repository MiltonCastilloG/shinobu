# Test Run 10 report: Shinobu B with `refactor` skill v2 (Phase 1), on jung 2.12 `analysis-queue`

Date: 2026-12-12, 10:03 → 10:17 UTC. A B-only rerun of Test Run 9 with Shinobu at `b38cc2f` (Phase 1 `refactor` v2 on top of `a3245f7`). The task (`jung` 2.12 `analysis-queue`), base commit (`e9c45f5`), model (`claude-sonnet-5-5`, medium effort, bypass permissions), settled plan (`tr10/2.12-plan.md`), and start prompt match TR8/TR9.

**What changed since TR9 (`a3245f7` → `b38cc2f`):**
- `a3245f7` (landed immediately after TR9) reverted `red`'s 1-`describe`-per-scenario / small-`it` rule back to TR8's 8-case structure while keeping TR9's no-sleep rule and root-folder old-test search.
- `b38cc2f` (**this experiment — `refactor` v2 Phase 1**):
  - `green-refactor/SKILL.md`: expanded scope to sibling files and shared utilities; added a 5-item Smell Checklist (duplication, boundary & layout fit, dead code & unused exports, state & type hygiene, complexity & nesting) and public-contract-freeze / one-smell-per-verify guardrails.
  - `red-refactor/SKILL.md`: added a 3-item Test Smell Checklist (real-time waits, monolithic test file / repeated setup, dead mocks & unused helpers) with assertion-preservation guardrails.
  - `sheep-refactor.md`: required an explicit **Smell Audit** (`Checked` / `Fixed` / `Skipped: <reason>`) across all 8 checklist items before `Result: - refactor: done`.
  - `build-task/SKILL.md`: required Variant A result lines to report refactor status (`- build: done | refactor: <summary or clean>`).

**Human verdict:** "Great, we will keep this change then"

**Headline:** **Decision gate PASSED on all metrics (blind judge Overall 4.3 vs TR9 B's 4.0 [+0.3], Code Quality 4.5, 0 regressions, `refactor` cost $0.14 sheep / $0.17 phase), and TR10 B is the cheapest, fastest Split (B) run yet on Test Case 1 ($2.55 whole run / $2.23 without start & plan, 13.7 min, 0 handbacks, 0 missed old test files).** `sheep-refactor` v2 produced a complete 8-item Smell Audit and removed two real dead-code smells (`stopAnalysisQueue` + `stopped` flag in `analysis-queue.ts`, unused export `POLL_INTERVAL_MS` in `usePolling.ts`). **Attribution caveat:** much of the Code Quality lift (Architecture & Fit 5 vs 4, Clarity 5 vs 4) came from `green` already producing cleaner code in TR10 B (`usePolling.ts`, SQL in `db.ts`, separate `retryError` state), while `refactor` v2 skipped splitting the 704-line test file (which kept Test Clarity at 3).

## 1. Summary

| | **TR10 B** | TR9 B | TR8 B | TR6 B |
|---|---:|---:|---:|---:|
| **Cost, without start and plan** | **$2.23** | $3.28 | $2.64 | $2.51 |
| **Active time, without start and plan** (min) | **12.9** | 17.9 | 13.6 | 16.2 |
| Cost / time, whole run | **$2.55 / 13.7** | $3.72 / 18.8 | $3.09 / 14.5 | $2.88 / 17.1 |
| API calls | **103** | 127 | 107 | 127 |
| Sheep / review rounds | **5 / 1** | 7 / 1 | 7 / 1 | 7 / 1 |
| Scenarios / red's cases | 8 / 9 `it`s (2 `describe`s) | 8 / 31 (28 `it`s, 8 `describe`s) | 8 / 8 | 7 / 7 |
| First red: time, output tokens | 492 s, 57,405 | 664 s, 74,239 | 490 s, 61,139 | 352 s, 37,443 |
| Old test files red missed | **0** | 1 (`ui/src/App.test.tsx`) | 1 (`tests/referral-partners.test.tsx`) | 7 |
| Handback (red, then green again) | **$0.00 · 0.0 min** | $0.30 · 2.6 min | $0.24 · 1.5 min | $0.60 · 4.8 min |
| **Refactor phase cost / sheep cost / time** | **$0.17 / $0.14 / 1.4 min** | $0.17 / – / – | $0.19 / – / ~1.1 min | $0.17 / – / ~1.0 min |
| Breaks caught, of 15 | **13** | 13 | 12 | 13 |
| Probe failures, of 18 (P8 not counted) | 7 (P8 passed: 12/19) | 6 | 5 | 7 |
| `pnpm test:all` / check / typecheck | green ×2 / old warning only / clean | green ×2 / old warning only / clean | green / old warning only / clean | green / 2 new `any` warnings / clean |
| Task test file: lines, longest `it`, `sleep` waits | 704, 75 lines, **0** | 875, 32 lines, 0 | 754, 110 lines, 4 | – |
| Feature / test lines | +237 −38 / +1,082 −169 | +189 −38 / +1,271 −127 | +198 −44 / +1,058 −135 | +259 −45 / +928 −101 |
| LLM judge — Code Quality (1–5) | **4.5** | 4.0 | 4.0 | 3.5 |
| LLM judge — Readability (1–5) | **4.0** | 4.0 | 4.0 | 4.0 |
| LLM judge — Test Clarity & Maintainability (1–5) | **3** | 4 *(3 in TR9 single-run)* | 3 | – |
| LLM judge — Overall (1–5) | **4.3** | 4.0 | 4.0 | 3.8 |

Cost by phase (cut at each sheep's start, parent turns between sheep included in the preceding phase):
- `start-and-plan`: $0.32 (0.8 min; `sheep-plan` $0.18, 0.6 min)
- `red`: $1.57 (8.2 min; `sheep-red` $1.53, 8.2 min)
- `green`: $0.33 (2.1 min; `sheep-green` $0.31, 2.1 min)
- `refactor`: $0.17 (1.4 min; `sheep-refactor` $0.14, 1.4 min / 83 s, 9 calls, 3,565 output tokens)
- `review`: $0.16 (1.0 min; `sheep-review` $0.12, 0.9 min)

## 2. Refactor v2 Telemetry & Smell Audit

`sheep-refactor` ran for **83 s** (1.4 min), **9 API calls**, **3,565 output tokens**, costing **$0.14** ($0.17 including parent orchestration). It touched **10 lines** (net **−8 lines**) across 2 files (`backend/src/analysis/analysis-queue.ts` and `ui/src/lib/usePolling.ts`) and re-verified with `pnpm check && pnpm typecheck && pnpm test:all` (all green).

### Smell Audit output (all 8 checklist items accounted for)

| Pass | Checklist Item | Status | What `sheep-refactor` v2 reported / did |
|---|---|---|---|
| **Pass 1** | 1. Duplication (in-diff & sibling) | **Skipped** | Polling already extracted into `ui/src/lib/usePolling.ts`. Retry handlers in `PatientDetail` and `SessionDetail` (~10 lines each) differ in post-success action (reload list vs set session); judged a shared helper forced. |
| **Pass 1** | 2. Boundary & layout fit | **Checked** | New SQL (`listPendingAssignedSessionIds`, `retryFailedSession`) lives in `db.ts` in established section order; queue lives in `backend/src/analysis/analysis-queue.ts`. |
| **Pass 1** | 3. Dead code & unused exports | **Fixed (2) / Skipped (2)** | **Fixed:** deleted unused `stopAnalysisQueue()` and its `stopped` flag in `analysis-queue.ts` (simplified drain loop to `for (;;)`), and unexported unused `POLL_INTERVAL_MS` in `usePolling.ts`. **Skipped: imported by tests:** kept `whenAnalysisQueueIdle` and `requeuePendingSessions`. |
| **Pass 1** | 4. State & type hygiene | **Checked** | Retry error has its own `retryError` state slot in both pages; 0 new `as any` / `as never` casts. |
| **Pass 1** | 5. Complexity & nesting | **Checked** | No nesting > 3 levels. |
| **Pass 2** | 1. Real-time waits | **Checked** | 0 `sleep` / `setTimeout` waits in the test diff. |
| **Pass 2** | 2. Monolithic test file / repeated setup | **Skipped** | `tests/analysis-queue-tr10b.test.tsx` is 704 LOC, but prompt names it as the single `test_file` and splitting module-level `vi.mock` + helpers risked changing test behaviour; setup already factored into local helpers. |
| **Pass 2** | 3. Dead mocks & unused helpers | **Checked** | Every import and helper used; `tsc --noUnusedLocals` clean. |

### Recurring `jung` 2.12 smell check (TR5–TR9 vs TR10 B)

| Recurring Smell (TR5–TR9) | Present in TR10 B? | Cleaned by `refactor` v2 or avoided earlier? |
|---|---|---|
| Duplicated 3s polling `useEffect` across `PatientDetail` & `SessionDetail` | **No** | Avoided by `green` (`ui/src/lib/usePolling.ts`, 14 lines). |
| Duplicated `handleRetry` across pages | Minor (~10 lines each) | Audited by `refactor` v2; explicitly skipped because post-success actions differ. |
| Raw SQL outside `db.ts` | **No** | Avoided by `green` (`listPendingAssignedSessionIds` & `retryFailedSession` in `db.ts`). |
| Shared `error` state between upload and retry | **No** | Avoided by `green` (dedicated `retryError` state in both pages). |
| Unused exports / dead code (`analysisQueueIdle` in TR6) | **Yes → Fixed** | **Caught & fixed by `refactor` v2:** deleted `stopAnalysisQueue` + `stopped` flag; unexported `POLL_INTERVAL_MS`. |
| `as any` / `as never` casts in feature diff | **No** | 0 casts in feature diff; verified by `refactor` v2. |
| `sleep(...)` / `setTimeout(...)` waits in tests | **No** | Avoided by `red` (kept from `a3245f7`); verified by `refactor` v2. |
| Monolithic task test file / long `it` blocks | **Yes (704 LOC, max `it` 75 lines)** | **Not fixed:** `refactor` v2 skipped splitting the single `test_file`, and the blind judge docked Test Clarity to 3 for 70–100 line `it()` blocks. |

## 3. Quality & Regression Check

- **`pnpm test:all` (×2 in scratch clone):** run 1 exit 0 (25 s), run 2 exit 0 (26 s).
- **`pnpm typecheck`:** exit 0 (clean).
- **`pnpm check`:** exit 0, 1 pre-existing warning in `backend/scripts/therapist-analysis.ts` (untouched by diff).
- **Deliberate breaks: 13 of 15 caught** (matches TR9 B's 13/15 and TR6 B's 13/15; +1 over TR8 B's 12/15).
  - Caught: `M1`, `M2`, `M3`, `M5`, `M7`, `M8`, `M9`, `M10`, `M11`, `M13`, `M14`, `M15`, `M16`.
  - Survived: `M4` (removing `patient_id === null` guard in `enqueueAnalysis`, because `runJob` re-checks `patient_id === null` before calling `analyzeSession`) and `M6` (removing `startAnalysisQueue()` in `index.ts`).
  - Note: 5 breaks (`M2`, `M3`, `M4`, `M6`, `M8`) initially returned `NOT RUN` due to TR10 B's code wording (`startAnalysisQueue()`, `{ ok: true, queued: false }`, `db.ts` vs `analysis-queue.ts` match collision); matching variants were added to `shinobu_test_runs/harness/cases/case-1/breaks.py` and all 5 were rerun cleanly.
- **Probes: 11 of 18 passed (7 failed)** excluding `P8` (which also passed: 12/19 total).
  - Failed: `P6` (one undecryptable pending row stops recovery of others), `U4` ×3 (polling network error on patient/session page, 500 JSON on patient page), `U5` (double-click Retry shows error), `U6` (upload stored but list refresh fails shows "Upload failed"), `U7` ("Uploaded!" lacks `role="status"`).
- **Zero handbacks & zero missed old test files:** `red` updated 20 existing test files + 2 helpers (`test/backendHelpers.ts`, `test/fakeApi.ts`), catching both `tests/referral-partners.test.tsx` (TR8's miss) and `ui/src/App.test.tsx` (TR9's miss).

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes (Candidate 1 = TR10 B, Candidate 2 = TR9 B; single-output G-Eval, no pairwise)

| Dimension | **TR10 B (split)** | TR9 B (split) | Delta |
|---|---:|---:|---:|
| Architecture & Fit (1–5) | **5** | 4 | +1 |
| Correctness & Robustness (1–5) | **4** | 4 | 0 |
| **Code Quality (avg)** | **4.5** | 4.0 | **+0.5** |
| Clarity & Simplicity (1–5) | **5** | 4 | +1 |
| Test Clarity & Maintainability (1–5) | **3** | 4 | −1 |
| **Readability (avg)** | **4.0** | 4.0 | **0.0** |
| **Overall (avg)** | **4.3** | 4.0 | **+0.3** |

**Reasoning & evidence (de-anonymized from `tr10/judge/output.md`):**
- **TR10 B (Candidate 1):**
  - *Architecture & Fit (5):* Clean layering throughout: DB queries live in `backend/src/db/db.ts` (`listPendingAssignedSessionIds`, `retryFailedSession` matching `assignSessionToPatient` / `AssignRefusal`), queue orchestration lives in `backend/src/analysis/analysis-queue.ts`, `sessions-route.ts` mirrors `ASSIGN_REFUSALS` with `RETRY_REFUSALS`, startup recovery hooks into `index.ts` alongside `startSyncScheduler()`, and UI polling is shared via `ui/src/lib/usePolling.ts` with dedicated `retryError` state in both `PatientDetail.tsx` and `SessionDetail.tsx`.
  - *Correctness & Robustness (4):* `enqueueAnalysis` enforces `patient_id !== null` and `status === "pending"` at the queue boundary, `drain()` cleans up `active` in `finally` with no race on `draining`, and `retryFailedSession` is transactional and guards `deleted_at IS NULL`. Minor rough edges: `SessionDetail.tsx` `usePolling` callback lacks `.catch()` and a stale-response guard, and `requeuePendingSessions(database)` queries `database` while `enqueueAnalysis` reads module-level `db`.
  - *Clarity & Simplicity (5):* Concise, self-explanatory naming (`waiting`, `active`, `draining`, `retryFailedSession`, `usePolling`), thin route handlers, and consistent `retryError` handling across both pages.
  - *Test Clarity & Maintainability (3):* Real backend+UI integration and clean existing-test updates without wall-clock sleeps, but each `it()` block in `tests/analysis-queue-tr10b.test.tsx` (especially S4, S7, S8) bundles 3–5 separate scenarios with repeated mid-test `cleanup()`/`unmount()` calls into 70–100 line monoliths, and `test/backendHelpers.ts` couples backend tests to internal `whenAnalysisQueueIdle` via an `import.meta.glob` staging workaround.
- **TR9 B (Candidate 2):**
  - *Architecture & Fit (4):* Raw SQL in `backend/src/routes/analysis-queue.ts` instead of `db.ts`, queue placed under `routes/`, `PatientDetail.tsx` reuses upload `error` state for `handleRetry`, and duplicated 3s polling `useEffect` across both pages.
  - *Correctness & Robustness (4):* Race-free FIFO queue and transactional retry, with minor rough edges (`enqueueAnalysis` doesn't refuse invalid sessions at enqueue time, silent `catch {}` in `work()`, missing `try/catch` and stale-response guard in `SessionDetail` polling).
  - *Clarity & Simplicity (4):* Compact 50-line queue, with minor blemishes from duplicated polling and inconsistent retry error state.
  - *Test Clarity & Maintainability (4):* Focused `describe`/`it` blocks and public-API `waitForAnalysis` helper, with minor drawbacks from internal `node_modules` path mock, `flush(100)` loops, and duplicated `drainQueue()`.

## 4. Decision Gate & Takeaways

| Gate Criterion | Bar | TR10 B | Met? |
|---|---|---|---|
| Blind judge Overall delta vs TR9 B | ≥ +0.3 | **+0.3** (4.3 vs 4.0) | **yes** |
| Code Quality ≥ 4.5 or Readability ≥ 4.5 | ≥ 4.5 | **Code Quality 4.5** | **yes** |
| Regressions (`test:all` ×2, check, typecheck, breaks) | 0 | **0** (green ×2, clean, 13/15 breaks) | **yes** |
| `refactor` cost | ≤ $0.35 | **$0.14** sheep / **$0.17** phase | **yes** |

**Verdict: PASS (with an attribution caveat).**
1. **`refactor` v2 worked as designed:** unlike v1's silent no-ops in TR3–TR8, `sheep-refactor` v2 audited all 8 checklist items explicitly, kept cost flat at **$0.14** (83 s), caught and deleted two genuine dead-code smells (`stopAnalysisQueue` + `stopped` flag; unused `POLL_INTERVAL_MS` export), and introduced 0 regressions.
2. **Honest attribution:** TR10 B's +0.5 Code Quality jump over TR9 B was **not** caused solely by `refactor` v2 — `green` in TR10 B already produced `usePolling.ts`, put SQL in `db.ts`, placed the queue under `backend/src/analysis/`, and separated `retryError` state before `refactor` ran. Meanwhile, TR10 B's large cost/time drop ($2.55 / 13.7 min vs TR9 B's $3.72 / 18.8 min) came primarily from `a3245f7` reverting `red` from 31 cases back to 9 cases and `red` missing 0 old test files (0 handbacks).
3. **One remaining `red-refactor` blind spot:** `sheep-refactor` v2 skipped splitting the 704-line test file because the prompt names one `test_file` and splitting module-level `vi.mock` felt risky — leaving 75-line `it()` blocks that kept Test Clarity at 3.
4. **Recommended next check before Phase 2:** if you want pure single-variable isolation of `refactor` v2 without `green` variance, replay `sheep-refactor` v2 directly on TR9 B's (or TR7 B's) pre-refactor worktree checkpoint (~$0.20) to verify it actively fixes TR9 B's duplicated polling, raw SQL leak, and shared `error` state.

## 5. Method and Limits

- **Session:** `65149390-7eae-4ed5-a266-9c28fd7f8c54`, run via `claude -p --model claude-sonnet-5-5 --effort medium --dangerously-skip-permissions --name tr10-b` at Shinobu commit `b38cc2f`.
- **Worktree:** `worktrees/jung-tr10-b-analysis-queue-tr10b` (uncommitted, untouched during measurement).
- **Raw data:** `~/repositories/shinobu-test-runs/tr10/` (`backup/b/`, `data/measure.md`, `data/measure-phases.md`, `data/check-b.txt`, `data/check-b-probes.log`, `data/breaks-b.json`, `judge/output.md`).
- **Blind LLM judge:** `code-quality-judge` rubric `v1` run in a fresh read-only `Gemini 4 Neon (Medium)` subagent with only `tr10/judge/task.md`, `candidate_1.diff` (TR10 B, `tr10b`/`tr10-b` masked as `candidate`), and `candidate_2.diff` (TR9 B, copied from `tr9/judge/candidate_1.diff`). Single sample.
- **Note on `a3245f7`:** TR9 ran at `f87460b`, and `a3245f7` landed on `main` immediately afterward (reverting `red`'s small-`it` rule while keeping no-sleep and root search). TR10 ran on `b38cc2f` (`a3245f7` + `refactor` v2), so TR10 B vs TR9 B reflects both `refactor` v2 and the `a3245f7` `red` revert.
