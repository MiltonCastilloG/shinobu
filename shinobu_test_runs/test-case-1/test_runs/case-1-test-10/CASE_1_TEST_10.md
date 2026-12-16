# Test Run 11 report: Shinobu B with H3 (merged `plan` + `red`, thin `spec.md`), on jung 2.12 `analysis-queue`

Date: 2026-12-14, 20:51 → 21:07 UTC. A B-only rerun of Test Run 10. The H3 change is uncommitted on top of `f1bc2d1`. It has a single mode (Mode A / `merged` removed). The task (`jung` 2.12 `analysis-queue`) and the settled plan (`tr11/2.12-plan.md`) are the same as TR10's.

**Implementation:** `claude-sonnet-5-5` (medium effort, bypass permissions) in **Claude Code**, session `b2dee5fb-43f6-4ade-9f7b-84c85b23656f`. **LLM judge:** Gemini 4 Neon (Medium), rubric v1, blind (see §5).

**What changed since TR10 (H3 + light H2, option B):**
- `sheep-plan` creates the worktree and writes a **thin `spec.md`**: the header and `## Overview` only, with no `## Scenarios` and no `Tests to update`. In the same pass it writes the failing tests, proves them, and updates the old tests that break (`- plan: done | <n> cases, <k> already passing`).
- `shinobu.md` routes `plan: done` straight to `green`. `sheep-red` is kept only for rework (`green: changes → red`, `review: changes → red`).
- `review-execution` checks the diff (implementation plus new and updated tests) against `spec.md`'s Overview.
- **The start prompt changed.** The case-1 Shinobu prompt used to say "have it copy the Spec and Design word for word into spec.md, then write only the Scenarios". That would have overridden the thin spec. With the user's OK, `cases/case-1/case.json` now says "pass {spec} to sheep-plan as the settled spec."

**Human verdict:** _pending (after the Neon judge)._

**Headline:** **H3 missed its cost and time target. The whole run cost $3.25 in 15.6 min, against TR10 B's $2.55 in 13.7 min (+$0.70, +1.9 min). The target was ≤ ~$2.15.** The pipeline itself was clean: 4 sheep, 1 review round, 0 handbacks, 0 missed old test files, and `test:all` green twice. The merge saved little because the merged `sheep-plan` ($2.20, 10.2 min) cost more than TR10's `plan` + `red` together ($1.71, 8.8 min). Two reasons:
1. Plan built and ran an **unrequested throwaway implementation prototype** in a scratch copy to prove the tests could pass. That stage cost about $0.63 and 2.3 min.
2. The **thin `spec.md` dropped the plan's Design**, so `green` never saw the planned names and boundaries. `green` named the recovery function `queuePendingSessions()` (no `database` argument) instead of `requeuePendingSessions(database)`. It left recovery unguarded in `runSessionSync`, accepts non-pending sessions at enqueue, and wrote the polling inline in both pages. Probes fell to 9 of 18 (TR10: 11 of 18).
3. The **blind LLM judge scored TR11 B 3.5 / 4.5 / 4.0 overall** against TR10 B's 4.5 / 4.5 / 4.5 (Code Quality −1.0, missing the ≥ 4.3 gate), independently flagging the unguarded `queuePendingSessions()`, the unwedged-prone `drain()`, and the duplicated inline polling.

## 1. Summary

| | **TR11 B (H3)** | TR10 B | Delta |
|---|---:|---:|---:|
| **Cost / active time, whole run** | **$3.25 / 15.6 min** | $2.55 / 13.7 min | **+$0.70 / +1.9 min** |
| API calls | 96 | 103 | −7 |
| Sheep / review rounds | 4 / 1 | 5 / 1 | −1 sheep |
| Scenarios / cases | 8 / 8 `it`s (5 `describe`s) | 8 / 9 `it`s (2 `describe`s) | |
| Test-writing sheep: time, output tokens | `plan` 10.2 min, 77,424 | `plan` 0.6 min + `red` 8.2 min, 57,405 (red only) | +1.4 min |
| Old test files missed | **0** (15 test files + 2 helpers updated) | 0 (20 + 2) | 0 |
| Handback (red, then green again) | **$0.00 · 0.0 min** | $0.00 · 0.0 min | 0 |
| Breaks caught, of 15 | **12** | 13 | −1 |
| Probe failures, of 18 (P8 not counted) | **9** (probes ran with `requeuePendingSessions` → `queuePendingSessions`) | 7 | +2 |
| `pnpm test:all` / check / typecheck | green ×2 / old warning only / clean | green ×2 / old warning only / clean | |
| Task test file: lines, `sleep` waits | 654, **0** | 704, 0 | −50 |
| Feature / test lines | +211 −35 / +953 −114 | +237 −38 / +1,082 −169 | |
| LLM judge: Code Quality / Readability / Overall | **3.5 / 4.5 / 4.0** | 4.5 / 4.5 / 4.5 (orig: 4.5 / 4.0 / 4.3) | −1.0 / 0.0 / −0.5 |

### Cost by sheep vs TR10 B

| Sheep | TR11 B: cost · wall · calls · output | TR10 B: cost · wall |
|---|---|---|
| parent (Shinobu) | $0.42 · – · 16 · 7,153 | ~$0.27 (whole run minus sheep) |
| `sheep-plan` (plan + red) | **$2.20 · 10.2 min · 55 · 77,424** | `plan` $0.18 · 0.6 min + `red` $1.53 · 8.2 min = **$1.71 · 8.8 min** |
| `sheep-green` | $0.31 · 2.0 min · 11 · 8,524 | $0.31 · 2.1 min |
| `sheep-refactor` | $0.16 · 1.2 min · 7 · 2,214 | $0.14 · 1.4 min |
| `sheep-review` | $0.16 · 1.2 min · 7 · 3,123 | $0.12 · 0.9 min |
| **Total** | **$3.25 · 15.6 min** | **$2.55 · 13.7 min** |

### Inside `sheep-plan` (cut by timestamp, list prices)

| Stage | Time (UTC) | Calls | Output | Cost |
|---|---|---:|---:|---:|
| Read skills and code; worktree | 20:52:05–20:54:44 | 27 | 18,750 | $0.85 |
| Write the test file and update old tests | 20:54:46–20:58:13 | 11 | 41,423 | $0.67 |
| Prove: run tests, **build a scratch prototype**, run every suite against it, `check` | 20:59:15–21:01:35 | 16 | 15,333 | $0.63 |
| Write `spec.md`, reply | 21:02:12 | 1 | 1,918 | $0.05 |

## 2. What H3 did

- **`plan` + `red` in one spawn: yes.** One `sheep-plan` wrote the worktree, `spec.md`, the 8 failing cases in `tests/analysis-queue-tr11b.test.tsx` and the updates to 15 old test files and 2 helpers (`test/backendHelpers.ts`, `test/fakeApi.ts`). Result: `- plan: done | 8 cases, 0 already passing`.
- **Thin `spec.md`: yes.** It has a header, then `## Overview` with R1–R11 in plain words, an "Unchanged" line and 4 picked defaults. It has no `## Scenarios`, no `Tests to update` and no file names. It is 4.5 KB.
- **Straight to `green`: yes.** The log is `plan: done` → `green: done` → `refactor: done` → `review: pass` (2 minors). There was no `green → red` handback and no `review → red` rework, so `sheep-red` never ran.
- **`green` and `refactor` ended without a `Result:` line.** Shinobu wrote `green: done` and `refactor: done` from their prose. **`refactor` made no edits** (TR10's v2 removed 2 dead-code smells), and it left the duplicated inline polling as it was.
- **Plan wrote `spec.md` last.** It wrote the tests first (20:58) and `spec.md` at 21:01:43, after proving. That's the reverse of the skill's step order, with no visible effect here.
- **Shinobu pasted the whole settled plan (Spec and Design) into sheep-plan's prompt** (8 KB) instead of passing the path. Plan used the Design to write the tests. The S1 mock path and the `settleAnalysis()` helper are pinned to `backend/src/analysis/analysis-queue.ts` and `whenAnalysisQueueIdle()`. Shinobu then had to forward that one fact to `green` by hand ("the planned queue module must be at … exporting whenAnalysisQueueIdle()"). Nothing else from the Design reached `green`.

## 3. Quality & Regression Check

- **`pnpm test:all` (×2 in the scratch copy):** run 1 exit 0 (31 s), run 2 exit 0 (31 s).
- **`pnpm typecheck`:** exit 0. **`pnpm check`:** exit 0, with the one old warning.
- **Probes: 9 of 18 passed (9 failed), P8 not counted.** The probe file did not load: it finds the queue module by `export function requeuePendingSessions`, and this arm exports `queuePendingSessions()`. The probes were rerun by hand with that one name changed, as in TR9 (`data/check-b-probes-renamed.log`).
  - Passed: P1, P2, P3, P4, U1, U2, U3, U4 (500 JSON on session page), U8.
  - Failed: **P5** (storing the outcome throws a DB error: the queue should continue and the next sync recover; TR10 passed), **P7** (enqueueing a non-pending session on an idle queue kills it; TR10 passed: TR11's `enqueueAnalysis` checks only `patient_id`, not `status === "pending"`, which the plan's R3/Design asks for), P6, U4 ×3, U5, U6, U7 (the same 7 as TR10).
- **Deliberate breaks:** **12 of 15 caught** (TR10: 13).
  - Caught: M1, M2, M5, M7, M8, M9, M10, M11, M13, M14, M15, M16.
  - Survived: **M3** (no re-check when a job starts), **M4** (enqueue accepts a session without a patient; also survived in TR10, because `runJob` re-checks `patient_id`), **M6** (startup recovery removed from `index.ts`). M6 most likely survives because `startSyncScheduler()`'s startup sync also calls `queuePendingSessions()`, so S1 still sees the session analyzed. M3 most likely survives because `analyzeSession` already keeps tombstones for deleted sessions, and no case queues a session that leaves `pending` while it waits. Neither reason was traced further.
  - On the first pass, 10 breaks printed `NOT RUN`, and M7 wrongly showed `SURVIVED`: its SQL-only variant removed a guard the route also checks. TR11 variants (marked `# TR11 B`) were added to `cases/case-1/breaks.py` for M1–M9 and M15, with M7's variant removing both checks. Each was dry-run on a source copy, then all 10 were rerun (`breaks tr11 b M1 … M15`).
- **Review's two minors:** `SessionDetail.tsx`'s poll has no `try/catch`. The queue is tied to the global `db`, so `runSessionSync` recovers only when `database === db`. The second exists because `green` never saw the plan's `requeuePendingSessions(database)`.

### Code shape vs TR10 B (for the judge)

| | TR11 B | TR10 B |
|---|---|---|
| Queue module | `backend/src/analysis/analysis-queue.ts`, 59 lines | same path |
| Recovery | `queuePendingSessions()`, global `db`; `runSessionSync` calls it only `if (database === db)`, not guarded by `try/catch` | `requeuePendingSessions(database)` |
| Enqueue refusal | `patient_id === null` or missing only; pending check moved to `runJob` | patient **and** `status === "pending"` |
| Polling | inline `setInterval` in `PatientDetail.tsx` and `SessionDetail.tsx` (duplicated) | shared `ui/src/lib/usePolling.ts` |
| DB reads | `listPendingAssignedSessionIds` in `db.ts` | same |

## 4. Root causes

1. **The merged sheep did not get cheaper. It added a stage.** No skill asks for it (`plan-task`, `red-implementation` and `build-rules` say nothing about a prototype), but plan copied the worktree to its scratchpad and wrote a full queue module and UI changes there. It ran every suite against that copy, then deleted it. That proving stage cost $0.63 and 2.3 min; running the new tests alone would have cost only part of that. TR10's `red` did not do this. The likely trigger is plan-task step 5's "prove every case fails on its own assertion (or already passes)" together with the plan's new duty to deliver a green-able contract, with no `green` downstream in the same spawn to check against. Plan's reading stage ($0.85) also costs more than TR10's `plan` ($0.18) plus the reading part of `red`. Plan now reads the code for tests and for the spec in one long-context pass, and each later call pays to re-read that larger cache.
2. **A thin `spec.md` loses the Design, and `green` relies on it.** The plan's Design fixed the module path, `requeuePendingSessions(database)`, the enqueue refusal for non-pending sessions, and "guarded so it never throws or blocks a run". The Overview keeps R1–R11 as behaviour, and the tests pin only what they call. So `green` built only what the tests check (task-format: "a behaviour no test checks won't get built"). It chose its own names, dropped the `database` argument, and skipped the guard and the pending check. This cost 2 probes (P5, P7) and created review's second minor. The harness's probe lookup also broke on the new name.
3. **The parent cost more ($0.42 vs ~$0.27).** Shinobu pasted the 8 KB plan into the sheep-plan prompt, and it carries a longer context through the 4 spawns.

**What it suggests (not done):**
- In `plan-task`, forbid prototype implementations. "Fails on its own assertion" needs no passing proof: green and review prove that.
- Keep the user's Design reachable from `green` when the user supplied one. For example, `spec.md` could carry a `Source:` path to the settled plan that `green` reads, or a short `## Constraints` list of the names and boundaries the user fixed. That restores H2's "light" part without the Scenarios section.
- If H3 is kept, have the harness probe find the queue by `enqueueAnalysis` + `whenAnalysisQueueIdle`, or accept both names.

## 5. LLM judge

Judge: **Gemini 4 Neon (Medium)**, rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), blind, run in Antigravity (`~/repositories/shinobu-test-runs/tr11/judge/output.md`). TR10 B was re-judged blindly alongside TR11 B; it scored **4.5 / 4.5 / 4.5** vs TR10's original **4.5 / 4.0 / 4.3** (+1 on Test Clarity, +0.5 Readability, +0.2 Overall; Code Quality unchanged).

| Dimension | TR11 B | TR10 B (re-test) | Delta |
|---|---:|---:|---:|
| Architecture & Fit (1–5) | 4 | 5 | −1 |
| Correctness & Robustness (1–5) | 3 | 4 | −1 |
| **Code Quality (avg)** | **3.5** | **4.5** | **−1.0** |
| Clarity & Simplicity (1–5) | 5 | 5 | 0 |
| Test Clarity & Maintainability (1–5) | 4 | 4 | 0 |
| **Readability (avg)** | **4.5** | **4.5** | **0.0** |
| **Overall (avg)** | **4.0** | **4.5** | **−0.5** |

**Condensed reasoning (de-anonymized):**
- **TR11 B (3.5 / 4.5 / 4.0):**
  - *Architecture & Fit (4):* Cleanly scoped, but retry validation lives in `backend/src/routes/sessions-route.ts` instead of a transactional DB helper with a refusal union like `assignSessionToPatient`; the 3s polling `useEffect` is duplicated between `ui/src/pages/PatientDetail.tsx` and `ui/src/pages/SessionDetail.tsx`; `retryError` renders inside the upload card instead of near the session list.
  - *Correctness & Robustness (3):* `drain()` in `backend/src/analysis/analysis-queue.ts` has no `catch` around `await runJob(id)` and does not reset `worker = null` in a `finally` block, so an unexpected DB error wedges the queue permanently (matching probe P5). `if (database === db) queuePendingSessions();` in `backend/src/sync/sync-operation.ts` is unguarded (violating `runSessionSync`'s non-throwing contract) and skips recovery for non-default `database` instances.
  - *Clarity & Simplicity (5):* Concise (`analysis-queue.ts` is 59 lines), crisp naming (`enqueueAnalysis`, `queuePendingSessions`, `whenAnalysisQueueIdle`, `resetFailedSession`, `retrySession`), straightforward flow.
  - *Test Clarity & Maintainability (4):* Clear behavioral specs (S1–S8) in `tests/analysis-queue-tr11b.test.tsx` using held promises and fake timers without sleeps; minor deduction for mocking `../backend/node_modules/@hono/node-server/dist/index.mjs` by internal path and relying on import order for S1.
- **TR10 B (4.5 / 4.5 / 4.5):**
  - *Architecture & Fit (5):* Idiomatic throughout: `retryFailedSession` / `RetryRefusal` in `backend/src/db/db.ts` and `RETRY_REFUSALS` in `sessions-route.ts` mirror `assignSessionToPatient`; `ui/src/lib/usePolling.ts` shares polling across both pages; `retryError` sits below the session list; `runSessionSync` wraps `requeuePendingSessions(database)` in `try/catch`.
  - *Correctness & Robustness (4):* Transactional retry, upfront `status === "pending"` check in `enqueueAnalysis`, and `drain()` catches unexpected errors so `draining = null` is always reached. Minor rough edges: `requeuePendingSessions(database)` still delegates to `enqueueAnalysis(id)` on the global `db`, and `SessionDetail.tsx`'s poll callback lacks a `.catch()`/unmount guard.
  - *Clarity & Simplicity (5):* Clean decomposition and naming (`retryFailedSession`, `startAnalysisQueue`, `requeuePendingSessions`, `usePolling`) with lean UI diffs.
  - *Test Clarity & Maintainability (4):* Clear S1–S8 specs wiring UI tests directly to `app.request` (`routeUiToBackend`) plus an app-load regression test; minor deductions for the SQL-regex `Proxy` in S4, slightly narrowing `ui/src/App.test.tsx`, and `import.meta.glob` indirection in `test/backendHelpers.ts`.

## 6. Decision gate

| Criterion | Bar | TR11 B | Met? |
|---|---|---|---|
| Cost | ≤ ~$2.15 (−$0.40 to −$0.70 vs $2.55) | $3.25 (+$0.70) | **no** |
| Active time | −2 to −4 min vs 13.7 | 15.6 (+1.9) | **no** |
| Breaks | ≥ 12/15 | 12/15 | yes (at the bar) |
| Old-test misses | 0 | 0 | yes |
| Judge Overall | ≥ 4.3 | **4.0** (TR10 B: 4.5) | **no** |

**Recommendation: `revert`** — H3 missed cost ($3.25 vs ≤ $2.15), active time (15.6 vs −2 to −4 min), and Judge Overall (4.0 vs ≥ 4.3, with Code Quality −1.0 behind TR10 B); even subtracting the unrequested $0.63 prototype wouldn't beat TR10's cost, while dropping the Design from `spec.md` directly caused the robustness and architecture regressions. (If revisited later, apply the two §4 fixes first: forbid prototypes in `plan-task` and keep the user's Design reachable from `green`.)

## 7. Method and limits

- **Session:** `b2dee5fb-43f6-4ade-9f7b-84c85b23656f` (Claude Code desktop, started as a linked session `tr11-b`, `claude-sonnet-5-5`, medium effort, bypass permissions). Shinobu at `f1bc2d1` plus the uncommitted H3 changes in `workflow-runtime/`. `.claude/agents` and `.claude/skills` are symlinks to `workflow-runtime/`, so no install step was needed.
- **Worktree:** `worktrees/jung-tr11-b-analysis-queue-tr11b`, uncommitted and untouched by judging.
- **Raw data:** `~/repositories/shinobu-test-runs/tr11/`: `backup/b/`, `data/measure.md`, `data/check-b.txt`, `data/check-b-probes.log` (failed load), `data/check-b-probes-renamed.log`, and `data/breaks-b.json`.
- **Prompt change:** case-1's Shinobu prompt changed (see the top), so TR11's start prompt differs from TR10's in one sentence.
- **Probes** were run outside the harness with one name changed. The harness's own `check` recorded "probe file did not load".
- **Single sample.** One run of a stochastic pipeline. The prototype behaviour may not repeat.
