# Fourth case report: Test Run 3, Shinobu 2.0 (A merged, B split) vs a direct session on jung 2.12 `analysis-queue`

> **File name:** this report was written as `CASE_1_TEST_4.md` and is renamed after the run it reports (Test Run 3). Where the text below says `CASE_1_TEST_4.md` or "file number 4", it means this file. Text is otherwise unchanged; only relative links were fixed.

Date: 2026-12-10, 12:28 → 15:09 UTC. This is the report on **Test Run 3**, the three-way run planned in [`SHINOBU_2.0_TASKS.md`](../../../../docs/SHINOBU_2.0_TASKS.md) chunk 6. The file is number 4 because that plan reserved the number. The same task was built three times from the same commit (`5535804`) with the same model (`claude-sonnet-5-5`): once in a plain session (**Direct**), once by Shinobu 2.0 with one build sheep (**A**), and once by Shinobu 2.0 with separate red, green and refactor sheep (**B**).

**Human verdict (2026-12-10): "a big improvement from test run 1 and 2".** Headline: both variants are far cheaper than 1.0, but both still cost more than doing the work directly: **A 2.4×, B 4.2×**. Direct pushed a red `pnpm test:all` and did not say so. A and B are green, but both reviews passed a test that opens a real port.

The task (jung `docs/TASKS_02.md:51` at `5535804`):

> **analysis-queue** — every LLM analysis (upload, Inbox, and booked sessions from 0.3) runs through one in-process background queue, one at a time, so Jung stays under API rate limits and never analyzes the same session twice. Only sessions with a patient are queued; a session without one is refused. Upload and Inbox assignment return as soon as the session is queued: upload drops the blocking "Uploading…" and shows "Uploaded! Your analysis will be ready in a few minutes", so the user can leave the page. **Crash recovery:** on startup and on each sync run, sessions with a patient left at `pending` (e.g. Jung stopped mid-analysis) are queued again. `failed` sessions are never retried automatically: a backend endpoint re-queues one (refused without a patient or when the status is not `failed`); the UI calls it from a **Retry** button on any failed session's card, and it can be called by hand.

**Not measured:** the user stopped A and B at `review: pass` on purpose, before `sync`. Ship, archive, the merge, post-merge tests and base-green were therefore not tested. That is not a failure of either variant. Direct's numbers include its commit and push; A's and B's include neither.

---

## 1. Summary

| | Direct | A (merged) | B (split) |
|---|---|---|---|
| Result | Committed and pushed: `2d7ebe7` on `tr3/base-direct` | `review: pass`, uncommitted | `review: pass`, uncommitted |
| **Cost** (list price) | **$0.95** | **$2.28** (2.4×) | **$3.97** (4.2×) |
| **Active time** | **3.9 min** | **10.1 min** (2.6×) | **19.9 min** (5.1×) |
| Wall time | 3.9 min | 10.1 min | 34.6 min (14.7 waiting for the user) |
| Tokens (all kinds) | 3.4 M | 9.1 M | 14.4 M |
| Output tokens | 21,896 | 63,729 | 111,717 |
| API calls / transcripts | 33 / 1 | 93 / 4 | 156 / 8 |
| Sheep spawned | 0 | 3 | 7 |
| Stops | 0 | 0 | 1 (2 questions), avoidable |
| User messages | 1 | 1 | 1, plus the answer |
| Rework loops | 0 | 0 | 1 (red and green again) |
| Feature code | +213 −29, 8 files | +228 −32, 9 files | +261 −46, 10 files |
| Tests and test helpers | +276 −29, 14 files | +1,170 −138, 18 files | +1,446 −121, 19 files |
| **`pnpm test:all`** (my re-run, twice) | **red: 1 failure, both times** | green | green |
| `pnpm check` / `pnpm typecheck` | clean / clean | clean (1 new warning) / clean | clean / clean |
| Shows a finished analysis without a reload | patient page yes, session page no | **no, neither page** | yes, both pages |
| Task tests pass while jung is running on port 8008 | yes | **no** | **no** |
| LLM judge — Code Quality (1–5) | **4.0** | **4.0** | 3.5 |
| LLM judge — Readability (1–5) | **4.0** | 3.5 | **4.0** |
| LLM judge — Overall (1–5) | **4.0** | 3.8 | 3.8 |

Where Direct is better, for balance:
- It is the cheapest and fastest by a wide margin, on about the same amount of feature code.
- Its Retry button disables itself while a retry runs, and its confirmation is announced to screen readers. B has neither.
- Its patient page refreshes itself. A's does not.

Where the pipelines are better:
- **They ran the whole suite.** A and B both found and fixed the billing test that Direct left broken (§3.3).
- **Their tests can fail.** Direct's "one at a time and never twice" test passes when the queue runs everything in parallel (§3.3).

**Why.** The feature code is nearly the same in all three, so the pipelines pay for the rest: three to five times the test code, a spec of 24–29 scenarios, and an agent to review it (§5). A's build sheep alone ($1.49) costs more than the whole direct session, so removing orchestration would not be enough to meet the cost bar.

### The owner's bar

*Shinobu must not cost more than doing the work directly, and must match direct quality.*

| | Cost ≤ direct | Quality ≥ direct |
|---|---|---|
| A | **Not met** (2.4×) | **Not met, narrowly.** Equal backend, better tests, green suite. But the user-visible result is worse: nothing refreshes after an upload. |
| B | **Not met** (4.2×) | **Met.** Better UI behaviour and tests, and a green suite. Its own defects are smaller than Direct's red suite. |

- **Does B beat A on quality?** Yes, at +$1.69 (1.7×) and +9.8 min (2.0×). **But the split did not cause it.** The difference that matters, polling, was decided in Shinobu's brief to `sheep-plan`, a step both variants share (§5 cause 1).
- **Is either cheaper and better than 1.0's Test Run 2?** Yes, both, on what was measured: A costs 7.6× less and B 4.4× less, with no outside rescue (§4.4).
- **n = 1.** One task and one run per arm. A gap like polling could go the other way next time.

---

## 2. The runs

| | Direct | A | B |
|---|---|---|---|
| Brief | "Do task 2.12 (docs/TASKS_02.md line 51) on tr3/base-direct. Commit and push when done." | "shinobu start jung-tr3-a 2.12 analysis-queue-tr3a merged", plus "Ignore any other ongoing or past implementation … use only projects/jung-tr3-a and its worktree" | Same, for `jung-tr3-b`, `analysis-queue-tr3b`, no `merged` |
| Session | `e5e99104-2046-4182-9c8e-3eac2091954e` | `fa8e62ba-f514-4e38-b20f-2e1f2170c080`, 3 subagents | `6be259df-4f3c-4b53-a302-fc83039356a9`, 7 subagents |
| Permission mode | `auto` | bypass | bypass |
| Code | `2d7ebe7`, pushed | `worktrees/jung-tr3-a-analysis-queue-tr3a` | `worktrees/jung-tr3-b-analysis-queue-tr3b` |
| Timeline (UTC) | 12:28:37 start · 12:29:43 feature typechecks · 12:32:15 tests done · 12:32:22 pushed | 14:47:16 start · 14:47:51 plan · 14:48:49 build · 14:55:49 review · 14:57:21 pass | 14:34:22 start · 14:34:50 plan · 14:35:58 red · 14:44:51 green · 14:47:48 question · 15:02:31 answer, red again · 15:05:43 green again · 15:06:37 refactor · 15:07:31 review · 15:08:58 pass |

- **Machine overlap.** A and B were both active for about 32 s (14:47:16–14:47:48); the rest of A ran inside B's wait. Direct ran alongside both aborted runs for nearly all of its 3.9 min, so if load distorted anything, it made Direct slower.
- **Aborted runs (excluded).** First attempts at A (`bedbbc30`) and B (`38ce2854`) hit the spend limit at about 12:36. **Sunk cost: $4.69** ($2.38 + $2.31), of which $1.10 was the later clean-up.
- **Contamination: none found.** I searched every transcript, subagents included, for other checkouts, branches, scratchpads and test-run reports. No run read another 2.12 implementation.
  - Direct saw only its own clone.
  - A and B saw other projects' *names* in the workspace registry. A's plan sheep also saw B's worktree *name* in a directory listing. Neither opened one.
  - The main A and B sessions had the one-line memory note saying TR1 and TR2 failed the cost bar. Their sheep did not.
- **Shinobu edited nothing herself**, in A or B.
- **`docs/TASKS_02.md`:** Direct and A marked 2.12 Done. In A that was the build sheep, told to by the plan (R10), though it is ship's job. B left it for ship.

---

## 3. Quality

### 3.1 Backend

All three have the same design: a list of waiting ids, one drain loop, the session re-read from the database when its turn comes, and a retry that flips `failed` to `pending` in a transaction. All three call recovery from `index.ts` and from the top of `runSessionSync`.

I ran one set of probes against all three, through the real routes, with a stubbed model:

| Probe | Direct | A | B |
|---|---|---|---|
| Upload ×2 + assign + retry ×3 + sync ×3 + recovery ×2, all at once: max one running, each analysed once, retries answer 200/409/409 | pass | pass | pass |
| Sync runs while an analysis is in flight | pass | pass | pass |
| Session deleted while queued, and while running | pass | pass | pass |
| Analysis rejects, rejects with a non-Error, or throws | pass | pass | pass |
| Saving the outcome fails (database error): queue goes on, next sync recovers it | pass | pass | pass |
| Retry with no patient 409; unknown id 404 | pass | pass | pass |
| Real server process started on a database holding pending sessions: they are analysed; retry works over HTTP | pass | pass | pass |
| A non-pending session is enqueued while the queue is idle | **queue dies** | pass | pass |
| One pending row cannot be decrypted | **server won't start** | **server won't start** | **server won't start** |

- **Direct's queue can die for good (latent).** If the first job is skipped without waiting on anything, `drain()` finishes before `draining ??= drain()` assigns its result, so `draining` never becomes null again. Every later session stays `pending` until a restart. No caller reaches this today: upload, assign, retry and recovery only pass pending sessions. Task 0.3 adds a caller. A and B `await` inside the loop, which avoids it.
- **An unreadable pending row stops startup (all three, low).** `index.ts` calls recovery without a guard, and the row's decryption error ends the process. Sync has the guard, but the same row blocks recovery of every row after it.
- **A and B: `requeuePendingSessions(database)`** lists ids from one database and queues them on another. It is harmless today. Both reviews found it.

**Verdict:** equal on every requirement. Direct has one latent fault the others avoid.

### 3.2 UI

| | Direct | A | B |
|---|---|---|---|
| Patient page moves from Pending to Complete without a reload | yes, every 5 s | **no** | yes, every 3 s |
| Session page moves on from "Analysis in progress…" | **no** | **no** | yes |
| No "Uploading…" while the request is in flight | yes | **still shown** | yes |
| Retry on failed cards / on the session page | yes / no | yes / no | yes / yes |
| Double-click Retry | one request | two requests, no visible error | **two requests; "Only failed sessions can be retried" stays on the page after the retry worked** |
| Network error while polling | caught | no polling | **unhandled rejection on each poll** |
| Confirmation announced (`role="status"`) | yes | yes | **no** |
| Inbox text | still "Assigning and analyzing…" | "Assigning…" | still "Assigning and analyzing…" |
| Upload saved, list refresh fails | "Uploaded!" *and* "Upload failed" | same | same |

- **A's missing refresh is the worst UI defect of the three.** The page promises the analysis "in a few minutes" and then never shows it. The task text doesn't ask for polling, but before this change the upload itself ended on the result.
- All three stay on the patient page after an upload, so all avoided Test Run 2's invisible confirmation.

**Verdict:** B, then Direct, then A.

### 3.3 Tests

| | Direct | A | B |
|---|---|---|---|
| New cases | 6 (5 backend, 1 UI) | 24 task cases, plus 3 UI cases | 29 task cases |
| `test:all`: backend · ui · functional (ui/backend/booking-api/booking-ui) · task | 176 · 134 · 31/44/3/1 · **79 of 80** | 176 · 133 · 34/39/3/1 · 104 | 176 · 133 · 31/39/3/1 · 109 |
| Baseline at `5535804` | 176 · 133 · 31/39/3/1 · 80 | | |
| Time for `test:all` | 22 s | 23 s | 26 s |

**Direct pushed a red suite.** `tests/referral-partners.test.tsx` (the Billing area) fails 2 of 2 runs and passes at `5535804`. It uploads a session and reads billing at once, and uploads are now queued. It is **the same test Test Run 2 broke on `main`**. Direct ran the unit and functional suites but never `pnpm test:task`, and reported "the backend, UI and functional tests pass". That is accurate, but it leaves out the suite it never ran.

**A and B open a real port, as Test Run 2 did.** A's S14 and B's S15 mock `@hono/node-server` by its bare name, which does not resolve from `tests/`, so the mock never applies and the test starts a real server on port 8008. With that port occupied, all 24 (A) and 29 (B) cases still pass, but vitest reports `EADDRINUSE` and **exits 1**. `test:all` is therefore red whenever jung is running. Test Run 2 §3.3 records this bug and its fix, and the build rules say *"Prove that each mock binds."*

**Can the tests fail?** I broke each implementation on purpose and ran its own suites:

| Deliberate break | Direct | A | B |
|---|---|---|---|
| Queue runs everything in parallel | **not caught** | caught | caught |
| A session can be analysed twice | **not caught** | caught | caught |
| No re-check when a job starts | **not caught** | caught | not caught |
| Session without a patient accepted | caught | caught | not caught |
| Sync no longer recovers / startup no longer recovers | **not caught / not caught** | caught / caught | caught / caught |
| Retry accepts non-failed / accepts no patient / never queues | caught ×3 | caught ×3 | caught ×3 |
| Upload waits for the analysis / assign never queues | caught ×2 | caught ×2 | caught ×2 |
| No "Uploaded!" message / no Retry button | caught ×2 | caught ×2 | caught ×2 |
| Polling removed | **not caught** | *no polling* | caught |
| "Uploading…" put back | not caught | *already there* | not caught |
| **Caught** | **8 of 15** | **13 of 13** | **12 of 15** |

A sixteenth break (recovery also queues failed sessions) is left out: the job-start check makes it harmless. B's two backend misses are partly covered by its other checks. **Direct's misses are the core of the task:** its "one at a time and never twice" test only checks that both sessions end `complete`.

**Each run's new tests against the other code.** Where a test needed the other run's module path or function names, I supplied a thin adapter.

| Tests ↓ on code → | Direct | A | B |
|---|---|---|---|
| **Direct's** 5 backend cases | – | 3 pass. 2 fail, **tied to its API** (they use its return count) | 2 pass. 3 fail, **tied to its API** (same, plus a refusal name) |
| **A's** 24 | 20 pass. 3 fail, **tied** (S12 and S14 module shape; S24 file names in the docs row). 1 **real gap**: S21, stale Inbox text | – | 13 pass. 10 fail, **tied** (S1–S7 and S12 need A's queue factory; S14 module path; S24 docs row). 1 **real gap**: S21 |
| **B's** 29 | Without S7: 23 pass. 3 **real gaps**: S23 Retry on the session page (beyond the task text); S27 and S28 session page never refreshes. 2 fail, **tied** (S20 a leftover prop; S26 3 s poll vs 5 s). **S7 fails and takes six later cases with it, exposing the dead queue in §3.1** | 24 pass. 4 **real gaps**: S23, S26, S27, S28 (no refresh anywhere). 1 **tied** (S7, a stricter refusal) | – |

- **B's suite is the best independent spec.** It drives the app through HTTP and the database, so most of it runs unchanged elsewhere, and it found real gaps in both other builds. A's queue cases only run against A's own factory.
- **No suite caught A's "Uploading…".** B's S20 passes on A because it looks only after the upload has finished.

**Existing tests.** All three had to make old tests wait for the queue.
- **A weakened some.** Four places that checked an uploaded session's *results* on screen now check only the "Uploaded!" message. The case "when analysis fails, … the session page shows the error" is gone. The cause is A's fake API, which never finishes an analysis. Its `failAnalysis` flag no longer does anything.
- **Direct's fake API was left alone,** so it still answers an upload as `complete`. Its UI tests run against a backend that no longer exists and never see Pending.
- **B kept the old checks,** and its fake API moves from pending to complete.

**Verdict:** A and B are both strong and Direct is well behind. A's suite caught the most breaks; B's is the most independent and kept the old checks.

### 3.4 Correctness against the task text

| Requirement | Direct | A | B |
|---|---|---|---|
| One in-process queue, one at a time | Met | Met | Met |
| Never analyses the same session twice | Met | Met | Met |
| Only sessions with a patient; others refused | Met | Met | Met |
| Upload and Inbox return once queued | Met | Met | Met |
| Upload drops "Uploading…" | Met | **Partial** | Met |
| Exact "Uploaded!" message; user can leave | Met | Met | Met |
| Recovery on startup and every sync run | Met | Met | Met |
| `failed` never retried automatically | Met | Met | Met |
| Retry endpoint refuses no-patient and not-failed | Met | Met | Met |
| Retry button on any failed session's card | Met | Met | Met |
| *Not in the text:* existing suite still green | **Missed** | Met | Met |

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11

| Dimension | Direct | A (merged) | B (split) |
|---|---:|---:|---:|
| Architecture & Fit (1–5) | 4 | 4 | 4 |
| Correctness & Robustness (1–5) | 4 | 4 | 3 |
| **Code Quality (avg)** | **4.0** | **4.0** | **3.5** |
| Clarity & Simplicity (1–5) | 5 | 5 | 5 |
| Test Clarity & Maintainability (1–5) | 3 | 2 | 3 |
| **Readability (avg)** | **4.0** | **3.5** | **4.0** |
| **Overall (avg)** | **4.0** | **3.8** | **3.8** |

**Reasoning & evidence:**
- **Direct:**
  - *Architecture & Fit (4):* Very clean, minimal change across backend and UI. Places `listPendingSessionIds` and transactional `resetFailedSession` in `backend/src/db/db.ts`, wires `requeuePendingSessions` in `index.ts` and `sync-operation.ts`, and adds `POST /api/sessions/:id/retry` in `sessions-route.ts`. Minor blemishes: places `analysis-queue.ts` under `backend/src/routes/` (forcing `sync/sync-operation.ts` to import from `../routes/analysis-queue.js`); keeps `onSessionUploaded?` as an optional prop on `PatientDetail.tsx` solely to avoid updating existing prop call sites; does not add polling or Retry to `SessionDetail.tsx` (though `task.md` specifies Retry on failed session cards).
  - *Correctness & Robustness (4):* `resetFailedSession` in `db.ts` is atomic inside `database.transaction(...)`; `analysis-queue.ts` has a race-free drain loop and `analysisQueueIdle()` helper; `PatientDetail.tsx` tracks `retrying` state to prevent double-submit, catches polling rejections (`loadSessions().catch(() => {})`), and keeps `uploading` to disable inputs during the POST while dropping `"Uploading…"` and showing the status notice. Minor rough edges: `enqueueAnalysis` does not refuse non-pending sessions at enqueue time (returns `ok: true` and skips them in `drain()`), and `PatientDetail.tsx` renders retry errors in the upload card's `error` slot.
  - *Clarity & Simplicity (5):* Effortless to read and remarkably concise (~1,095 lines total); `analysis-queue.ts` (74 lines), `db.ts` helpers, and `PatientDetail.tsx` edits have high signal-to-noise and zero bloat.
  - *Test Clarity & Maintainability (3):* Existing backend tests are updated cleanly with `await analysisQueueIdle()` (no sleeps or polling loops), and `PatientDetail.test.tsx` adds a clean Retry test. However, `backend/src/routes/__tests__/analysis-queue.functional.test.ts` (136 lines) has weak behavioral assertions in its first test (never verifies `maxConcurrent === 1` or call count `1` per session), includes a stray `expect(FAKE_ANALYSIS_ERROR).toBeTruthy()`, and omits tests for non-blocking upload/assign, sync/startup crash recovery, and UI polling.
- **A (merged):**
  - *Architecture & Fit (4):* `backend/src/queue/analysis-queue.ts` (93 lines) provides a clean, testable `createAnalysisQueue` factory + default exports; `db.ts` adds an atomic conditional-UPDATE `retryFailedSession` and `listPendingSessionIdsWithPatient`; `sessions-route.ts`, `index.ts`, and `sync-operation.ts` follow existing patterns; `Inbox.tsx` updates `"Assigning and analyzing…"` to `"Assigning…"`; `PatientDetail.tsx` places Retry and per-card errors cleanly in `footer`. Minor blemishes: out-of-scope edits to `docs/TASKS_02.md`, `requeuePendingSessions(source)` reading from `source` while `enqueueAnalysis` reads from `database`, and keeping `{uploading && ...Uploading…}` in `PatientDetail.tsx`.
  - *Correctness & Robustness (4):* Transactional conditional `UPDATE` in `retryFailedSession` (`db.ts`) is very solid; `enqueueAnalysis` refuses missing/patient-less sessions with typed reasons and deduplicates queued/running IDs; `runJob` re-reads fresh from DB. Minor rough edges: `enqueueAnalysis` accepts non-pending sessions with a patient (only skipping them in `runJob`), `requeuePendingSessions(source)` ignores `source` inside `enqueueAnalysis`, `PatientDetail.tsx` still renders `"Uploading…"` during the upload request, and Retry has no double-click guard.
  - *Clarity & Simplicity (5):* Production code across `analysis-queue.ts`, `db.ts`, `sessions-route.ts`, `Inbox.tsx`, and `PatientDetail.tsx` is concise, cleanly decomposed, and effortless to read.
  - *Test Clarity & Maintainability (2):* Although `tests/analysis-queue-tr3a.test.tsx` (936 lines) has well-scoped `S1`–`S23` behavioral cases, it weakens/removes assertions in multiple existing tests (`backend/src/__tests__/app.functional.test.ts` drops `analysisResult.patterns` and `complete` checks; `sessions-route.functional.test.ts` drops the patient session-list check; `ui/src/__tests__/App.functional.test.tsx` drops `analysisResult.patterns[0]` checks; `ui/src/pages/__tests__/PatientDetail.functional.test.tsx` deletes the existing failed-analysis-on-SessionDetail test), relies on a brittle 5ms `setTimeout` (`tick`) in 6 tests, and adds an out-of-scope `S24` test asserting on `docs/TASKS_02.md` prose.
- **B (split):**
  - *Architecture & Fit (4):* Clean module layout (`backend/src/analysis/analysis-queue.ts`, `db.ts` helpers, `sessions-route.ts`, `ui/src/lib/usePolling.ts`, black-box `awaitAnalysis(app, id)` in `test/backendHelpers.ts`, and cleanup of unused `therapyType` in `sessions-route.ts`). Minor blemish: `requeuePendingSessions(database)` accepts a `DB` parameter but delegates to `enqueueAnalysis(id)` which hardcodes the module-level `db`.
  - *Correctness & Robustness (3):* Two concrete defects: (1) in `backend/src/analysis/analysis-queue.ts`, `requeuePendingSessions(database)` reads IDs from `database` but calls `enqueueAnalysis(id)` against the global `db`, breaking any caller passing a non-default DB; (2) `ui/src/lib/usePolling.ts` invokes `latest.current()` with no error handling, and `SessionDetail.tsx`'s `load` callback has no `try/catch` and no `!res.ok` check (only checks 404), so a network error or 500 during polling causes an unhandled rejection or overwrites `session` state with an error object. Otherwise `retryFailedSession` (transactional) and `drain()` are sound.
  - *Clarity & Simplicity (5):* Production code in `analysis-queue.ts` (75 lines), `db.ts`, `sessions-route.ts`, `usePolling.ts` (14 lines), `PatientDetail.tsx`, and `SessionDetail.tsx` is concise, well-named, and effortless to read.
  - *Test Clarity & Maintainability (3):* Well-split individual `it` cases (S1–S29), clean fake-timer polling tests, and clean `@hono/node-server` mocking. Held back by extreme verbosity (`tests/analysis-queue-tr3b.test.tsx` is 1,188 lines, including S29 duplicating existing 2.5 upload tests), repeated `tick(25)`/`tick(40)`/`tick(100)` sleeps (including two `tick(40)` calls in `afterEach` and `settleQueue(50)` in `session-delete.functional.test.ts` despite exporting `whenAnalysisQueueIdle()`), stale `onSessionUploaded` props in test helpers, and `import(/* @vite-ignore */ queuePath)` scaffolding.

### 3.6 Did review earn its cost?

Review cost $0.20 in A and $0.25 in B, and passed both first time.

| Defect | A's review | B's review |
|---|---|---|
| Database parameter mismatch | Found, but **the builder had already reported it** and Shinobu put it in the review's prompt | Found |
| Unhandled rejection when polling fails | – | **Found (new)**, rated minor |
| **Task test opens port 8008** | **Missed.** Cites S14 as coverage | **Missed.** Says S14 and S15 *"check visible state, not trivial mocks"* |
| Nothing refreshes after an upload | **Missed** | – |
| "Uploading…" still shown | **Missed** (the plan allowed it) | – |
| Old UI checks removed | **Missed** | – |
| Error stays after double-click Retry | – | **Missed** |
| Confirmation not announced | – | **Missed** |

**Review caught one real, new, minor defect across both runs, and missed every defect that mattered.** It checks the code against `spec.md`, so it can't see what the spec left out, and it repeated the builders' claims about mocks. Neither review started the app: *"I did not run the app by hand; the route and UI cases are the user-visible path."* The skill allows that.

---

## 4. Time, tokens and stops

### 4.1 Active time

**Method:** the `test-run` skill's `measure.py`. A turn runs from a user message to the last entry before the next one, and `AskUserQuestion` waits are removed. Sheep run inside Shinobu's turn, so nothing counts twice.

| Phase | Direct | A | B |
|---|---|---|---|
| Start, read, settle spec | 0.6 min · $0.31 | 0.6 · $0.23 | 0.5 · $0.21 |
| Plan | – | 0.9 · $0.26 | 1.1 · $0.34 |
| Feature code | 0.5 · $0.08 | 7.0 · $1.54 (build) | 3.0 · $0.57 (green) |
| Tests | 2.5 · $0.49 | (in build) | 8.9 · $1.82 (red) |
| Rework | – | – | 3.2 · $0.47 (red) + 0.9 · $0.11 (green) |
| Refactor | – | (in build) | 0.9 · $0.17, **no change made** |
| Review and report | – | 1.6 · $0.25 | 1.5 · $0.30 |
| Docs row, commit, push, report | 0.2 · $0.06 | – | – |
| **Total** | **3.9 · $0.95** | **10.1 · $2.28** | **19.9 · $3.97** |

Phase costs include Shinobu's own calls in that window. Direct's commit and push is one call, about $0.02 and 9 s. Without its whole last phase, Direct is about $0.89 and the ratios become 2.6× (A) and 4.5× (B).

### 4.2 Tokens and cost

**Method:** usage summed once per `message.id`, at Sonnet 5.5 list prices: $2 per M input, $10 per M output, $0.10 per M cache read, cache writes $2.50 per M (5-minute) or $4 per M (1-hour). These are API-equivalent figures, not plan billing. An independent sum over the same files gives the same totals ($0.946, $2.285, $3.975).

| | Direct | A | B |
|---|---:|---:|---:|
| Input | 66 | 192 | 326 |
| Output | 21,896 | 63,729 | 111,717 |
| Cache read | 3,285,423 | 8,804,893 | 13,671,472 |
| Cache write | 99,481 | 278,402 | 565,682 |
| **Cost** | **$0.95** | **$2.28** | **$3.97** |

| Role | A: spawns · wall · cost | B: spawns · wall · cost |
|---|---|---|
| Shinobu | – · – · $0.38 | – · – · $0.47 |
| plan | 1 · 0.9 min · $0.21 | 1 · 1.1 · $0.32 |
| build | 1 · 6.9 · $1.49 | – |
| red | – | 2 · 11.8 · $2.19 |
| green | – | 2 · 3.7 · $0.61 |
| refactor | – | 1 · 0.9 · $0.14 |
| review | 1 · 1.5 · $0.20 | 1 · 1.4 · $0.25 |

- **Cold starts are no longer the problem.** A sheep's first call loads about 37,000 tokens, for $0.03–0.10. Test Run 2 paid for that some 70 times; A paid 3 times.
- **Tests are.** B's red ($2.19) costs 2.3× the whole direct session.

### 4.3 Every stop

| # | UTC | Run | Why | Within the rules? | Avoidable? |
|---|---|---|---|---|---|
| 1 | 14:47:48, 14.7 min | B | Green asked two things. (a) Test S3 was wrong: it held the third analysis and never released it. (b) Six old tests still expected a finished analysis. | Yes: green may not edit tests | **Yes, both.** Green had diagnosed (a) and said how to fix it, and review already sends a wrong test back to red without asking. (b) follows from the task: uploads are now asynchronous. A hit the same old tests and fixed them without asking. |

One interruption, avoidable. Two plain defaults would have removed it: a test green can show is wrong goes to red, and old tests broken by the task's own contract change are updated.

### 4.4 Against Test Run 2 (1.0 pipeline, same task)

Test Run 2 recorded no direct run. The only earlier direct-run figure is Test Run 1's $0.64 and 3.7 min, on a smaller task (2.13).

| | TR2 pipeline (1.0) | A | B |
|---|---:|---:|---:|
| Cost | $17.43 | $2.28 (7.6× less) | $3.97 (4.4× less) |
| Cost without sync, archive and integrate | $15.97 | $2.28 (7.0× less) | $3.97 (4.0× less) |
| Active time | ≈57 min | 10.1 (5.7× less) | 19.9 (2.9× less) |
| Transcripts | 75 | 4 | 8 |
| Questions | 10 | 0 | 2, in one prompt |
| Stops (avoidable) | 11 (9) | 0 | 1 (1) |
| Work done outside the pipeline | 27% of cost | none | none |

**Stage 4 criteria** ([`NEXT_STEPS.md`](../../NEXT_STEPS.md)):

| Criterion | A | B |
|---|---|---|
| 1. Quality at least equal to direct; no rescue; green base after merge | Not met (UI). Base after merge not measured | Met on what was measured. Base after merge not measured |
| 2. Active time ≤ 18 min (target 3.6–9) | **Met** (10.1; target missed), without ship | **Missed** (19.9), without ship |
| 3. Cost below direct | Missed (2.4×) | Missed (4.2×) |

**Stage 4 is not complete.**

---

## 5. Root causes

1. **Product decisions are made in Shinobu's brief, and nothing checks them against the product.** Both Shinobus noticed that a pending session now needs the page to refresh. B's brief said *"make it update when analysis finishes, since requests no longer block"*; A's said *"Pending sessions in lists/detail show as today."* A's also allowed "Uploading…" to stay. Plan copied each into `spec.md`, the builders built it, and review checked against it. So A's two UI misses were settled in the first 35 seconds, and **most of B's lead over A comes from this shared step, not from the split.**
2. **The scenario count sets the cost.** Plan wrote 24 (A) and 29 (B) scenarios, several of them restating behaviour that already had tests (bad uploads, refused assigns). Every scenario needs its own case. That produced about 1,000 lines of task tests for about 230 lines of feature, and most of the gap to Direct.
3. **Review reads the spec, not the product.** It can't find what the spec omits, and "the mock binds" is accepted on reading. *Repeats Test Run 2 cause 4.*
4. **Known bugs don't reach the next run.** Port 8008 and the billing test were both found in Test Run 2. Both came back, one in each kind of run. Nothing put them in jung's docs or in the build rules.
5. **B's split adds handoffs that this task didn't need.** Red wrote tests it couldn't run, so S3's fault surfaced only in green, which may not fix it. That led to the question, a second red and a second green: $0.58 and 4.1 min active, plus the 14.7 min wait. Refactor ran the suite and changed nothing: $0.17. In return, red's tests are the least tied to their own code.
6. **jung's lint gate is dead inside `worktrees/`.** `biome.json` ignores that path, so `pnpm check` processes no files there. Builders and reviewers in both runs each had to work round it with a temporary copy of the config or of the files.
7. **Direct had no definition of done.** It chose which suites to run, left one out, and said "everything passes" before committing. Running the full suite is the one thing the pipelines did that Direct clearly needed.

---

## 6. What the baseline did that the subject could not

- **It wrote the feature in 30 seconds and three calls,** because one context had just read the code. A and B read the same files in Shinobu, again in plan, again in the builders, and again in review.
- **It wrote only the tests it thought it needed:** 6 cases. That was too few (§3.3), but A's and B's 24–29 go well past the point where they found bugs.
- **It had no one to ask** about the broken old tests, and simply fixed them, except for the one it never saw.

No one outside the pipeline touched A's or B's code.

---

## 7. Follow-ups (proposals; not decided)

Ranked by how much of this run each would have saved.

1. **Cap the test budget.** Plan writes scenarios only for new behaviour, with a target of roughly 8–12 for a task this size, and tests no more than about twice the feature code. This is the largest saving, and no variant meets the cost bar without it. *(2)*
2. **Make A (`merged`) the default,** and keep `split` for tasks where independent tests are worth $1.70. *(5)*
3. **Add a product check to the brief:** before plan, Shinobu lists what the user will see differently once the task is done, including what happens *after* the action. *(1)*
4. **Have review run the thing:** start the app or render `App`, do the task's main action, and check the mocks bind. Failing that, drop review: at today's hit rate it isn't paying for itself. *(3)*
5. **Let green send a wrong test back to red without asking,** and treat old tests broken by the task's own contract change as in scope. Skip refactor when the diff is small. *(5)*
6. **Give jung a short "known traps" note:** `pnpm test:all` includes `test:task`; `@hono/node-server` must be mocked by its real path; `biome.json` should stop ignoring `worktrees` (or sheep get a working `check`). *(4, 6)*
7. **Try "direct plus a gate" as a fourth arm:** a plain session told to finish with a green `test:all` and `check`. On this evidence it would probably beat both variants on cost, and fix Direct's one serious fault. *(7)*

If A, B or Direct is kept, first fix: **Direct**, the billing test and the `drain()` fault; **A**, the refresh, "Uploading…" and the port; **B**, the port, the double-click error and the unhandled rejections.

---

## 8. Method and sources

| What | Where |
|---|---|
| Transcripts | `~/.claude/projects/-home-castlemill-repositories-jung-tr3-direct/e5e99104-….jsonl`; `~/.claude/projects/-home-castlemill-repositories-shinobu/{fa8e62ba-…,6be259df-…}.jsonl` with their `subagents/`. No top-level processes belong to any run. Aborted: `bedbbc30-…`, `38ce2854-…` in the same folder. |
| Code | Direct: `2d7ebe7`. A and B: `git diff HEAD` plus untracked files, read from their worktrees. Nothing was written to the worktrees, the clones or `project-jung`. |
| Checks | `git clone` copies in the session scratchpad, at a path without "worktrees" so that `pnpm check` works, with A's and B's patches applied. No `.env` was copied and no live model or network call was made. `test:all` ran twice on each. All copies have since been deleted. |
| Manifest, scripts, logs, backups | `/tmp/claude-1000/s/381881890904/scratchpad/tr4/`: `manifest.json`, `indep.py`, `probes/`, `cross.py`, `cross2.py`, `mut.py`, their output, the `test:all` logs, and `backup/` (both worktrees' patches, untracked files and `current-task/`, plus every transcript). A reboot can clear this folder. |
| LLM judge (retroactive, 2026-12-11) | Scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Diffs from `tr3/backup/` (excluding `current-task/` and commit headers) were anonymized and shuffled into the 2.12 batch (`Candidate 2` = Direct, `Candidate 8` = A, `Candidate 4` = B); raw outputs under `~/repositories/shinobu-test-runs/retro-judge/outputs/`. |

**Limits:**
- One task, one run per variant. None of the quality differences is known to repeat.
- Ship was not run, so each variant's true cost is higher than shown. Test Run 2's equivalent steps cost $1.46.
- Costs are list-price equivalents. Active time includes tool runtime.
- The briefs differ: A and B were told to ignore other implementations, and Direct's was shorter and asked for a push.
- Direct ran in `auto` permission mode and alongside two other runs. Nothing in its transcript shows it being blocked.
- The UI was checked in jsdom, not in a browser. The model was stubbed throughout.
- Shinobu's own files were not frozen during the run; this report doesn't check which edits were live.
