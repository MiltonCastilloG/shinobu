# Test Run 8 report: Shinobu B with the short plan format, on jung 2.12 `analysis-queue`

Date: 2026-12-11, 20:58 → 21:13 UTC. A B-only rerun of Test Run 6 after changing the plan format. The task, base commit (`e9c45f5`), model and settled plan are the same as before. (Test Run 7 is test case 2.)

**What changed since Run 6:**
- `spec.md` is now an Overview plus Gherkin scenarios. Each scenario ends with a `Tests to update` row, or `none found`, from plan's own search of the tests. There are no requirement ids, no Design section and no implementation notes. ([write-up of the replay that led to it](../case-1-test-6/SHORT_PLAN_REPLAY.md))
- Red treats that row as a start, searches again, and lists the tests plan didn't name.
- Review checks every changed old test against the scenarios.
- **The start prompt changed to match.** Runs 5 and 6 told plan to copy the settled plan's Spec and Design word for word. This run handed plan the same file and let it write `spec.md` in the new format.

**Human verdict:** "This run is good enough, I think." Headline: **red missed 1 old test file instead of 7, so the handback was much smaller and the run 2.6 min faster. It cost $0.13 more than Run 6, because red's search cost more. Red still dismissed the same old test without reading it.**

## 1. Summary

| | **TR8 B** | TR6 B | TR5 B |
|---|---:|---:|---:|
| **Cost, without start and plan** | **$2.64** | $2.51 | $3.30 |
| **Active time, without start and plan** (min) | **13.6** | 16.2 | 25.7 |
| Cost / time, whole run | $3.09 / 14.5 | $2.88 / 17.1 | $3.56 / 26.5 |
| API calls | 107 | 127 | 151 |
| Sheep / review rounds | 7 / 1 | 7 / 1 | 11 / 2 |
| Scenarios / red's cases | 8 / 8 | 7 / 7 | 8 / 13 |
| First red: time, output tokens | 490 s, 61,139 | 352 s, 37,443 | 520 s, 42,942 |
| Old test files red missed | **1** | 7 | 6 |
| Red's own cases broken | 1 | 3 | – |
| Handback (red, then green again) | **$0.24 · 1.5 min** | $0.60 · 4.8 min | $0.37 · 3.6 min |
| Breaks caught, of 15 | 12 | 13 | 12 |
| Probe failures, of 19 | **5** | 7 | 6 |
| `pnpm test:all` / check / typecheck | green / old warning only / clean | green / 2 new `any` warnings / clean | green |
| Task test file: lines, run time | 754, 1.9 s | –, 1.7 s | –, 23.5 s |
| Feature / test lines | +198 −44 / +1,058 −135 | +259 −45 / +928 −101 | +204 −38 / +1,016 −118 |
| LLM judge — Code Quality (1–5) | **4.0** | 3.5 | 4.0 |
| LLM judge — Readability (1–5) | **4.0** | 4.0 | 3.0 |
| LLM judge — Overall (1–5) | **4.0** | 3.8 | 3.5 |

Cost by phase: start and plan $0.45, red $1.60, green $0.42, red handback $0.13, green again $0.11, refactor $0.19, review $0.19. Costs are list-price equivalents.

## 2. Did the changes work?

**Plan: yes, mostly.**
- It wrote the new format: an Overview and 8 scenarios, no requirement ids, no Design section. File names appear only under `Tests to update`. The spec is 1,172 words, against 1,438 in Run 6.
- Every scenario has a `Tests to update` row, and two say `none found`.
- It searched with grep rather than copying the input's list. It added five files the settled plan's Design didn't name: `inbox-assign-flow`, `app`, `billing-route`, `patients-route` and `therapist-profile-route`. It said it hadn't opened each file and that red should search again.
- **It searched only `backend/src` and `ui/src`, not the root `tests/` folder.** So it missed `tests/referral-partners.test.tsx`, the one old test that ended up in the handback.
- It took 42 seconds and $0.25 for the sheep itself.

**Red: much better, one miss.**
- It updated 17 old test files and missed one, against 7 missed in Run 6 and 3 in the short-plan replay. It also added test helpers so old tests wait for the background analysis.
- It wrote one case per scenario (8 for 8). The replay wrote 15.
- It didn't run `git stash`.
- **The miss is the same file the replay missed.** Red looked at `referral-partners.test.tsx` only through `grep … | head -20`, then wrote that it reads dates and fees, not session status. Its rules now say to read each test as far as its checks before deciding it still holds. It didn't. That test uploads a session only to set up billing, and billing counts only finished sessions.
- **A miss like this can't show up before the code exists.** Before green, uploads still finish at once, so the old test passes. Only reading it would have caught it.
- Its own S5 case was broken: a test gate was never released. Green spotted it at once.
- First red was its most expensive step: 490 s and 61,139 output tokens, against 352 s and 37,443 in Run 6. It ran 56 shell commands, 32 of them searches. That is the cost of the search, and it was repaid by the smaller handback.

**Handback: much smaller.** Green handed back two tests with exact causes and fixes. Red fixed both in 42 seconds and green finished in another 37. Together that's $0.24 and 1.5 min, against $0.60 and 4.8 min in Run 6. Green didn't guess that anything was "already failing", as it did in Runs 5 and 6.

**Review: the new check was not really done.**
- It wrote that each changed old test matches a `Tests to update` entry and that no check was weakened. **It never looked at the old tests' diffs.** It read the code diffs and ran the suites, but not one diff of a test file. Its claim is also wrong for `referral-partners`, which no `Tests to update` row named (it was added in the handback).
- It read `spec.md` and `log.md` before the code again, against its rules. That's every run so far.
- It took 51 seconds and $0.14 for the sheep itself, and found none of the five probe failures below.

## 3. Quality

`test:all` passed twice in a fresh clone, the first time too. `check` shows only the old warning in `backend/scripts/therapist-analysis.ts`, and `typecheck` is clean. Run 6 had two new `any` warnings.

**Breaks: 12 of 15 caught.** The three that survived change nothing a user could notice in this code:
- **M3 and M4** also survived in Run 6. The worker no longer re-checks a session when its job starts, or the patient checks are removed. Nothing in this code can queue a session that breaks those rules.
- **M6**, removing the startup recovery call, survives because the sync scheduler's own startup run also recovers pending sessions. Startup recovery still happens.

The extra session-page breaks were all caught, including the failed-retry alert (X19), which survived in Run 6.

**Probes: 5 of 19 fail**, not counting P8, which fails only because it expects a different return shape from enqueue.
- **P6:** one unreadable pending row stops sync recovery from finishing the others.
- **U4:** when a poll gets a 500 error with a JSON body, the patient page goes blank (`sessions.some is not a function`).
- **U5:** a double-click on Retry shows "Only failed sessions can be retried" after a retry that worked.
- **U6:** if the upload is stored but the list refresh fails, the page says "Upload failed".
- **U7:** the "Uploaded!" message isn't announced to screen readers (no `role="status"`).

The code is small and plain: one 62-line queue module, a single SQL `UPDATE … WHERE status = 'failed'` for retry, and polling written inline in each page. Refactor only replaced one hard-coded interval and tidied the test file, for $0.19.

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11

| Dimension | TR8 B (split) |
|---|---:|
| Architecture & Fit (1–5) | 4 |
| Correctness & Robustness (1–5) | 4 |
| **Code Quality (avg)** | **4.0** |
| Clarity & Simplicity (1–5) | 5 |
| Test Clarity & Maintainability (1–5) | 3 |
| **Readability (avg)** | **4.0** |
| **Overall (avg)** | **4.0** |

**Reasoning & evidence:**
- **TR8 B (split):**
  - *Architecture & Fit (4):* Cleanly introduces a dedicated, zero-side-effect-on-import queue module (`backend/src/analysis-queue.ts`: `enqueueAnalysis`, `recoverPendingSessions`) wired into `backend/src/index.ts` alongside `startSyncScheduler()`, `backend/src/sync/sync-operation.ts` (`runSessionSync`), and `backend/src/routes/sessions-route.ts` (upload, assign, and new `POST /api/sessions/:id/retry`). Adds `retrySession` cleanly in `backend/src/db/db.ts` and `ui/src/api/sessions.ts`, and removes the now-unused `onSessionUploaded` prop across `ui/src/App.tsx` and `ui/src/pages/PatientDetail.tsx`. Minor blemishes: `recoverPendingSessions` runs a raw `SELECT id FROM sessions ...` query directly in `backend/src/analysis-queue.ts` instead of keeping SQL in `backend/src/db/db.ts`, and the `POLL_MS = 3000` polling effect + `handleRetry` logic are lightly duplicated between `ui/src/pages/PatientDetail.tsx` and `ui/src/pages/SessionDetail.tsx`. All edits to existing tests are justified by the async contract change.
  - *Correctness & Robustness (4):* Serial FIFO execution with deduplication (`known` `Set<number>`), fresh DB re-read in `work()` before `analyzeSession` (safely skipping sessions deleted or changed while queued), per-job `try/catch` so failures never halt the worker, and non-throwing `recoverPendingSessions` with PII-free warning. `retrySession` in `backend/src/db/db.ts` performs an atomic `WHERE id = ? AND status = 'failed' AND deleted_at IS NULL` update, and `POST /api/sessions/:id/retry` properly enforces `404` / `409` guards without leaking event titles. Minor rough edges: `PatientDetail.tsx` and `SessionDetail.tsx` do not disable the `Retry` button while the retry request is in flight (a quick double-click can trigger a spurious `409` error alert), `enqueueAnalysis` returns `true` for already-complete/failed sessions (deferring the `status === "pending"` check to `work()`), and `SessionDetail.tsx`'s `load` effect lacks a cancellation guard if `sessionId` changes mid-fetch.
  - *Clarity & Simplicity (5):* Production code is concise, idiomatic, and effortless to read on first pass. `backend/src/analysis-queue.ts` is 62 lines with crisp naming (`waiting`, `known`, `working`, `work`), `retrySession` in `backend/src/db/db.ts` is 8 lines, `POST /api/sessions/:id/retry` uses flat early returns, and the UI changes in `PatientDetail.tsx` and `SessionDetail.tsx` have straightforward control flow with no over-abstraction.
  - *Test Clarity & Maintainability (3):* Existing-test updates are minimal, clean, and preserve assertion strength via the reusable `waitForAnalysis` helper in `test/backendHelpers.ts`. However, `tests/analysis-queue-tr8b.test.tsx` (754 lines) packs 3–4 distinct behaviors into long monolithic `it(...)` blocks separated by `cleanup()` calls (e.g., `S1` is 110 lines, `S4` is 68 lines, `S8` is 90 lines), relies on several fixed `sleep(50)` / `sleep(100)` / `sleep(150)` waits and a 5-iteration microtask flush loop in `S8`, and couples to implementation details via `vi.mock("../backend/node_modules/@hono/node-server/dist/index.mjs", ...)` and a `db.prepare` spy matching `/pending/i` in `S4`.

## 4. Rules

- **Red didn't read the test it dismissed,** although its new rule asks for exactly that. The rule may need to be blunter, or plan's search must cover every test folder.
- **Plan searched only two folders.** "Every test and test helper" was taken as `backend/src` and `ui/src`. The rule could name the project's test folders, or say to search from the repository root.
- **Review's new old-test check was claimed but not done.** It may need a concrete step, such as running `git diff` on the changed test files.
- **Review read the spec first,** as in every run.
- **Shinobu's log** again has no `- ` before each line. Findings were copied in full this time.
- **Kept:** no questions, no commits, no sheep wrote the log, no `git stash`.

## 5. Method and limits

Session `f8dfe4c1-119a-48b2-a876-7e795ec950b0`; worktree `worktrees/jung-tr8-b-analysis-queue-tr8b`, uncommitted. Data in `~/repositories/shinobu-test-runs/tr8/`: checkpoints after each step in `checkpoints/`, breaks in `scripts/mut8.py`, measurements in `data/measure.md`. Checks ran in a scratch clone rebuilt from the `review: pass` checkpoint. Active time is start to finish; there were no waits.

- **LLM judge (retroactive, 2026-12-11):** scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Diff from `tr8/backup/b/code.diff` + `untracked.tgz` (excluding `current-task/`) was anonymized (`Candidate 9`); raw output under `~/repositories/shinobu-test-runs/retro-judge/outputs/group_B_tr8.md`.

**One run.** The gain in old tests found is large (7 → 1), but red and plan vary between runs. The breaks had to be rewritten for this run's code, so a break can differ slightly from Run 6's version. M16 in particular shows "Uploading…" whenever no upload has finished, since this code has no uploading state.
