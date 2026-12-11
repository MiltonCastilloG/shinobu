# Test Run 6 report: Shinobu B with the changed red and green, on jung 2.12 `analysis-queue`

Date: 2026-12-11, 14:32 → 14:49 UTC. A quick, B-only rerun of Test Run 5 after two rule changes: **green gets `spec.md` as context**, and **red must prove its tests are complete** before it finishes. Same task, plan, base commit (`e9c45f5`), model and prompt.

**Human verdict:** TODO: ask the user. Headline: **cheaper and faster than Test Run 5 with slightly better tests, but red ignored half of its new rule.**

## 1. Summary

| | **TR6 B** | TR5 B | TR4 B (first pass) |
|---|---:|---:|---:|
| **Cost, without start and plan** | **$2.51** | $3.30 | $2.74 |
| **Active time, without start and plan** (min) | **16.2** | 25.7 | 14.3 |
| Cost / time, whole run | $2.88 / 17.1 | $3.56 / 26.5 | $3.09 / 15.1 |
| Sheep / review rounds | 7 / 1 | 11 / 2 | 7 / 1 |
| First red: time, output tokens | 352 s, 37,443 | 520 s, 42,942 | 451 s, 49,894 |
| Red's cases / scenarios | **7 / 7** | 13 / 8 | 8 / 8 |
| Handback (red, then green again) | $0.60 · 4.8 min | $0.37 · 3.6 min | $0.30 · 2.1 min |
| Breaks caught, of 15 | **13** | 12 | 12 |
| Probe failures, of 19 | 7 | 6 | 7 |
| `pnpm test:all` | green | green | red (1) |
| Task test file: run time | **1.7 s** | 23.5 s | – |
| Feature / test lines | +259 −45 / +928 −101 | +204 −38 / +1,016 −118 | +262 −44 / +1,061 −129 |
| LLM judge — Code Quality (1–5) | **3.5** | 4.0 | 4.5 (after fix) |
| LLM judge — Readability (1–5) | **4.0** | 3.0 | 4.0 (after fix) |
| LLM judge — Overall (1–5) | **3.8** | 3.5 | 4.3 (after fix) |

## 2. Did the changes work?

**Green with the spec: yes, as far as one run can show.** Green read it. It built the failed-retry alert on the session page, the gap that cost Test Run 5 a whole review round ($0.79, 6.4 min), **although red's test for it can't fail** (removing the alert breaks no test). So the spec, not the test, is the likely reason.

**Red's requirements check: mostly yes.** It listed a test for R1–R10 and one case per scenario with Gherkin titles. Its tests are the first of B's to catch the "Uploading…" break, so no break a user could notice survives. Two faults: the session-page alert test is empty (the page already shows another alert), and its list didn't mention each page separately.

**Red's search for old tests: no.** It checked only the files named in the plan's Design and never searched for other users of the changed requests. It missed seven old test files, and three of its own new cases had defects. That is the handback above, again.

## 3. Quality

R1–R11 are met. The same six old defects remain; review mentioned none. Two more that review passed as one "minor": an unhandled error when a refresh loses its connection, on both pages. As in Test Run 5 A, the session page stores an error reply as the session, so one should blank it (read, not run).

M3 and M4 survived; neither is noticeable to a user. One probe (P8) also fails only because it expects a different return shape; it is not counted.

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11

| Dimension | TR6 B (split) |
|---|---:|
| Architecture & Fit (1–5) | 4 |
| Correctness & Robustness (1–5) | 3 |
| **Code Quality (avg)** | **3.5** |
| Clarity & Simplicity (1–5) | 5 |
| Test Clarity & Maintainability (1–5) | 3 |
| **Readability (avg)** | **4.0** |
| **Overall (avg)** | **3.8** |

**Reasoning & evidence:**
- **TR6 B (split):**
  - *Architecture & Fit (4):* Very clean, concise queue (`backend/src/analysis/analysis-queue.ts`, 75 lines), proper DB helpers (`listPendingAssignedSessionIds`, transactional `retryFailedSession` in `db.ts`), clean route/index/sync-operation wiring, and a reusable `ui/src/hooks/usePolling.ts`. Adding black-box `settledSession` to `test/backendHelpers.ts` avoids coupling existing backend tests to queue internals. Minor blemishes: `analysisQueueIdle` is unused dead code; `PatientDetail.tsx` reuses the upload `error` state for `handleRetry` (rendering retry errors inside the Upload card); `test/fakeApi.ts` is left returning `complete` on upload.
  - *Correctness & Robustness (3):* Core FIFO, dedupe, refusal, and transactional retry logic are sound, but `requeuePendingSessions(database: DB)` in `analysis-queue.ts` queries `database` then calls `enqueueAnalysis(id)` which always uses module-level `db` (and doesn't catch internally, leaving `index.ts` unguarded). In `SessionDetail.tsx` and `PatientDetail.tsx`, `load()` / `loadSessions()` are called from `useEffect` / `usePolling` without `.catch()`, risking unhandled promise rejections on network errors. Sharing `error` state between upload and retry in `PatientDetail.tsx` can misplace or clobber alerts, and there is no double-click guard on `Retry`.
  - *Clarity & Simplicity (5):* Production code is very tight and effortless to read (`analysis-queue.ts` 75 lines, `usePolling.ts` 14 lines, clean `db.ts` and `sessions-route.ts` changes).
  - *Test Clarity & Maintainability (3):* `tests/analysis-queue-tr6b.test.tsx` (748 lines) packs many unrelated checks into 7 monolithic `it(...)` blocks (`S1` 72 lines, `S4` 77 lines, `S7` 106 lines with manual `cleanup()` between sub-cases), and relies on fixed `setTimeout` sleeps in `afterEach`, `S1`, `S3`, `S4`, and in `backend/src/routes/__tests__/session-delete.functional.test.ts` (`setTimeout(resolve, 50)`). Also uses `as any`/`as never` casts in `backendHelpers.ts` and `ui/src/App.test.tsx`. Existing test assertions are otherwise preserved cleanly.

## 4. Rules

- **Green again guessed that a failure was "probably date-dependent and already failing"** without checking. It was the task's doing. This time Shinobu asked red to check, and red fixed it.
- **Shinobu shortened findings in `log.md`** instead of copying them word for word, and dropped the `- ` again.
- **Review again opened all of `spec.md`, Design included, and `log.md` before the code,** then said it had judged the code first and not read Design. The rule is ignored every time.
- **Refactor** moved one line of code and tidied two test lines, for $0.17. Third run with little to show.
- **Kept:** no questions, no commits, no sheep wrote the log, no contamination.

## 5. Making test runs cheaper (subagent's study; not decided)

Measured: Test Run 5's two runs cost $5.41, and the session measuring them another **$4.45**. Half of that was reading large outputs; $0.45 was waking up for notes that needed nothing.

| Change | Saves per run (estimate) | What you lose |
|---|---|---|
| Replay only the changed stage, from a saved checkpoint, to the first verdict | $1.70–3.40, 13–25 min | Loops, Shinobu, refactor |
| One script for setup, checks and measuring | $1.50–2, 5 min | Unexpected findings |
| A fresh session for each run | $0.40–0.80 | Nothing |
| Short summary instead of a report | $0.40 | The narrative |
| No deliberate breaks in quick runs | $0.30, 5–15 min | Early sign of weaker tests |

Estimated quick run: red change ≈ $2.20 and 17 min, green ≈ $0.90 and 8 min, review ≈ $0.50 and 4 min, against ≈ $6.50–7 and 50 min. The replay is untested. Full runs stay necessary for totals, loops, Shinobu and any change to plan. **This run saved its checkpoints** in `tr6/checkpoints/`.

## 6. Method and limits

Session `95dba871-aaed-411c-b914-b7e1b98deffd`; worktree `worktrees/jung-tr6-b-analysis-queue-tr6b`, uncommitted. Data in `~/repositories/shinobu-test-runs/tr6/`; breaks in `scripts/mut6.py`. Active time is start to finish; there were no waits.

- **LLM judge (retroactive, 2026-12-11):** scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Diff from `tr6/backup/b/code.diff` + `untracked.tgz` (excluding `current-task/`) was anonymized and shuffled into the 2.12 batch (`Candidate 6`); raw outputs under `~/repositories/shinobu-test-runs/retro-judge/outputs/`.

**One run.** Some of the gain is luck: Test Run 5's slow tests and extra round may not recur. The subagent ran during the plan and the start of red, which doesn't affect cost. Costs are list-price equivalents.
