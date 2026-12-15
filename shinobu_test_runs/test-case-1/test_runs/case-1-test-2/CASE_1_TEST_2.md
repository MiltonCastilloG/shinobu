# Second case report: Shinobu on jung 2.12 `analysis-queue-new`

Date: 2026-12-07 → 2026-12-08.

This was Shinobu's second full run on a real project, and its first that reached `main`. It started on 2026-12-07 at 16:26 UTC, while Test Run 1's pipeline (2.13 `patient-list-sort`) was still in its refactors. The two ran side by side for about 25 minutes. Test Run 1 §4.3 blames load from "the 2.12 pipeline" for its timeouts, and this is that pipeline.

The user started fresh from `main` and told Shinobu to ignore an earlier attempt at 2.12 (`project-jung:1`). That attempt was later cancelled with no archive, so **there is no A/B comparison this time**. Test Run 1 compared the pipeline against a direct session. This report compares the pipeline against its own result: how much of the merged code came from outside it.

**Human verdict (2026-12-08): the second test run is a fail on everything.** That includes code quality: the merged code is better only because an Opus agent, working outside the pipeline, stepped in (§6). The pipeline should never cost more than the work it orchestrates, least of all when it doesn't deliver better quality. Here it cost $17.43 and ≈57 min of active time. 27% of that cost paid for outside agents fixing what the pipeline built, and the merge still left `main` red.

The task (jung `docs/TASKS_02.md` 2.12, line 51), in full:

> **analysis-queue** — every LLM analysis (upload, Inbox, and booked sessions from 0.3) runs through one in-process background queue, one at a time, so Jung stays under API rate limits and never analyzes the same session twice. Only sessions with a patient are queued; a session without one is refused. Upload and Inbox assignment return as soon as the session is queued: upload drops the blocking "Uploading…" and shows "Uploaded! Your analysis will be ready in a few minutes", so the user can leave the page. **Crash recovery:** on startup and on each sync run, sessions with a patient left at `pending` (e.g. Jung stopped mid-analysis) are queued again. `failed` sessions are never retried automatically: a backend endpoint re-queues one (refused without a patient or when the status is not `failed`); the UI calls it from a **Retry** button on any failed session's card, and it can be called by hand.

The row still says **Not started** on `main` after the merge. Nothing in the pipeline updates the task source.

---

## 1. Summary

The right-hand column is Test Run 1's pipeline (a different, smaller task), for reference only.

| | Shinobu pipeline (2.12) | *Ref.: Test Run 1 pipeline (2.13)* |
|---|---|---|
| Result | On jung `main`, pushed: merge `1d3550c` (feature `a61c9ac`, main merged in `660d267`, archive `02c3727`). Close not yet run. **`main` is red after the merge** (§3.4). | *Stuck at sync with conflicts* |
| Wall time | 19 h 12 min (12-07 16:26 → 12-08 11:38 UTC), including a 4 h usage-limit stall and a 12 h overnight gap | *20 h 25 min* |
| Active time | **≈57 min** (§4.1) | *≈36 min* |
| Cost (API list prices) | **$17.43** (§4.2), of which **$4.64 (27%)** paid for work outside the pipeline | *$10.27* |
| API calls / transcripts | 597 / 75: parents 2 (one conversation), 53 subagents, 20 `loop.py` processes | *390 / 62* |
| Questions put to the user | **10** `AskUserQuestion` prompts, plus 2 consents given as plain messages (§4.3) | *8, in 6 prompts* |
| User messages needed | 7, plus one sent and withdrawn within 9 s, plus the 10 answers | *7* |
| Rework loops | 7: 19-test fix, port fix and re-review, timer scenario, retry bug, Opus refactor, UI bug fix, 2 gap fixes | *4* |
| Work done outside the pipeline | The parent agent rewrote 19 backend tests (and routed Inbox assign through the queue), fixed the port mock and fixed the UI bug and 2 spec gaps. An ad-hoc green sheep fixed a retry bug. An Opus agent refactored the queue and the tests outside the pipeline. | *A side session moved `app-load` out of `test:all`* |
| Feature code | +181 −43 in 7 files (backend +123 −36, UI +58 −7) | *+52 −4* |
| Tests | +1,198 −134 in 18 files: 10 task cases in `tests/analysis-queue-new.test.tsx` (+912), 10 backend functional files (+205 −77, 2 new scheduler tests among them), `test/backendHelpers.ts` (+16), 5 UI test files (+65 −57) | *9 cases, +488 lines* |
| LLM judge — Code Quality (1–5) | 3.0 | *2.5* |
| LLM judge — Readability (1–5) | 3.5 | *3.5* |
| LLM judge — Overall (1–5) | 3.3 | *3.0* |

Diff counts are `git diff --numstat b3f8449..a61c9ac`: 25 files, +1,379 −177.

Where the pipeline did well, for balance:
- **Spec took sensible defaults instead of asking.** It wrote 15 requirements, 13 acceptance criteria and 8 stated assumptions (in-memory FIFO, 404/409 refusals, no polling) with no open questions. Test Run 1's spec stopped with 3 questions.
- **Review caught two real defects:** the real-port leak (review 1) and the missing timer re-queue (review 2).
- **The ad-hoc green sheep diagnosed a non-obvious bug** from a single symptom (an empty `startedTranscripts()` list), confirmed it by temporary logging, and fixed it in one file.
- **Shinobu refused a sync yes that the parent agent had paraphrased.** It asked for the user's own words, as the consent rule says.
- **Shinobu explained clearly why it could not run green again** (§4.3 stop 9), and proposed three ways out with the trade-offs.
- **Sync, archive and integrate ran clean,** with no conflicts, in 6.8 min of wall time.
- **The archive report's suggestions were good ones:** save review verdicts, cover all sync triggers in the first scenarios pass, record why a step was jumped.

---

## 2. The run

| | Shinobu pipeline |
|---|---|
| Brief | "Shinobu in project jung, pull from main and start task 2.12, ignore previous implementation, you can call this task 2.12-new" |
| Sessions | One parent conversation stored as two files. `e6b245df-d1da-4341-8eeb-866288bec5a6` has 41 subagents. `1c8faf8a-2bc8-4be2-8692-d7193ca0de61` has 13 subagents, and it **contains the first file up to 12-07 21:56:26 UTC**, so the two are de-duplicated by uuid. Both are in `~/.claude/projects/-home-castlemill-repositories-shinobu/`. The 20 `loop.py` sheep are separate top-level transcripts there (§8). |
| Code | `a61c9ac` on `feature/analysis-queue-new` (base `b3f8449`), merged as `1d3550c` |
| Shinobu rules in force | The same as Test Run 1's build: `scenarios.v3` (`069c3af`), `loop-runner` and fewer-stops (`b749e50`), all merged by 12:34 UTC. Also live: black sheep (`f9fe557`, 15:51 UTC) and the `--host` key (`f1fbec2`, 15:29 UTC). `loop-runner-fixes` (`9dcf98b`, merged as `c8021f8` at 16:27 UTC) landed one minute after the start and before the loop ran at 16:34, so this was its first real run. |
| Timeline (UTC) | 12-07 16:26 start · 16:30 slug answer · 16:34–16:44 red/green ×9 · 16:44 green-refactor stops · 16:46 skipped · 16:47 red-refactor stops · 16:51 handoff written · 17:08 "Tests fixed", then usage limit · 21:10 resume · 21:11 fixes not found · 21:16–21:18 parent fixes 19 tests · 21:23 review 1 · 21:25 port fix · 21:28 review 2, timer scenario · 21:29–21:30 red/green #10 · 21:31 green-refactor stops · 21:40 Shinobu can't re-run green · 21:42 ad-hoc green · 21:44–21:49 refactors, review 3 passes · 21:56 sync yes refused · 12-08 10:01 message withdrawn · 10:06 Opus refactor · 10:13 UI bug question · 11:26 answered, UI fix · 11:29 gap fixes · 11:31 sync, archive · 11:37 sync, integrate · 11:38 done, close pending |

**Start.** The requested slug `2.12-new` was refused because slugs can't contain dots, and `analysis-queue` was taken by `project-jung:1`. The user picked `analysis-queue-new` from three options. `sheep-start` pulled `main` while jung's main checkout had uncommitted changes, and reported that. The base moved once during the task: at about 17:04 UTC, a side session (`2aab9a33`, Test Run 1's `app-load` change) fast-forwarded this worktree to `b3f8449` under its uncommitted work.

**The "rewind".** At 10:01:34 the user sent "NO SHINOBU, do it yourself, just make sure main work is left untouched", interrupted it 9 s later, and sent a different message instead. The conversation forked there: the second file continues from 21:56:26. No work was lost. `status.json` said `current_step: review`, `next_step: acceptance`. That matches what Shinobu had reported at 21:56 ("Last step: review. Next: acceptance"), so there was nothing to reconcile. At 11:31 Shinobu read the status with `bootstrap-context.py`, recorded acceptance with the user's own "yes, sync", and ran sync. But that yes now covered roughly 11 files of change that no review had seen (§3.4).

---

## 3. Quality

### 3.1 Backend

| | Pipeline as built (16:44, before outside fixes) | As merged |
|---|---|---|
| Queue | In `sessions-route.ts`: a module-level promise chain plus a closure per caller. **Inbox assign bypassed the queue** (`void analyzeSession(...)`), so an assign could run alongside a queued upload, breaking "one at a time". | `backend/src/routes/analysis-queue.ts` (59 lines, written by the Opus agent): one `queueAnalysis(id)` for all callers. It skips sessions already queued, and on its turn analyzes only if the session still exists, is pending and has a patient. Assign was moved onto the queue by the parent agent at 21:16. |
| Retry | Called `recoverPendingAnalyses()`, **queuing every pending session**, not just the retried one. This was a real bug, found by the ad-hoc green sheep. | Queues only that session |
| Recovery triggers | Server start and manual sync. The timer and the startup sync run did nothing. | Server start, startup sync run, timer runs and manual sync. Recovery errors after a scheduled run are caught and logged. |
| Contract | Upload and assign return 200 with the session `pending` at once. A delete during analysis now gets 200 instead of 404. | Same |
| Test hook | None. The 19 broken backend tests had no way to wait for the queue. | `analysisQueueIdle()`, exported for tests and used through `settleAnalyses()` in `test/backendHelpers.ts` |

**Verdict.** The merged design is sound and small: one serial queue, de-duplicated by id, reading state from the database on its turn, with durability coming from the `pending` status plus recovery. That is the right shape for a single-process app. But the pipeline did not produce that shape. Its own build had a second, unqueued path for assign, a retry that re-queued everything, and two of four recovery triggers. The shape came from the parent agent and the Opus refactor. This is Test Run 1's root cause 1 again: green built the smallest change per case, and nothing stepped back to design the queue.

Still weak in the merged backend:
- **"A session without a patient is refused"** is not built as written. `queueAnalysis` returns nothing and skips such a session on its turn. No caller passes one today, and the retry endpoint does answer 409. The Opus agent flagged this and left it.
- **The retry route checks and updates with inline SQL** rather than a `db.ts` helper. It's safe, because better-sqlite3 calls are synchronous. The Opus agent flagged this too.
- **The manual sync route calls `recoverPendingAnalyses()` without a guard.** If `runSessionSync` throws, nothing is re-queued and the request fails. A throw from recovery itself turns into a 500. The scheduler path has both guards.
- **The comment in `index.ts` is out of date.** It says analyses "resume on server start only", but sync runs now re-queue too. Startup therefore queues pending sessions twice (index and startup sync run). The de-duplication makes that harmless.
- **`.catch(() => {})` in the queue swallows any error silently.** An error outside `analyzeSession` leaves the session `pending` until the next recovery, with no log line.

### 3.2 UI

| | Pipeline as built | As merged |
|---|---|---|
| Upload confirmation | Rendered in `PatientDetail`, but `App.tsx` navigated to the session view on upload, so **it was never seen in the real app**. That broke `upload-ui-nonblocking`. The task test passed only because it rendered `PatientDetail` with a no-op `onSessionUploaded`. Three reviews passed it. | `onSessionUploaded` is removed, so you stay on the patient page and see the confirmation and the pending card (parent fix, 11:26) |
| Retry button | On failed cards, in the card header next to the status badge; refusal text in a `role="alert"` footer | Same |
| Lint | Biome clean on `ui backend test`. The one warning in the repo (`backend/scripts/therapist-analysis.ts`) predates the task. | Same |
| Typecheck | Passes | Passes (`pnpm typecheck`, exit 0, on a copy of `1d3550c`) |

Accessibility of the new controls:
- The Retry `<Button>` sits beside the card's header `<button>`, not inside it, so there are no nested buttons.
- Every failed card's button has the same accessible name, "Retry". With two failed sessions, a screen-reader user hears two identical buttons. An `aria-label` naming the session date would fix that.
- **The "Uploaded!" confirmation is a plain `<p>` with no `role="status"`,** so screen readers don't announce it. The page's error messages use `role="alert"`, and the Inbox and header use `role="status"` for their notices.

### 3.3 Tests

| | Pipeline (as merged) |
|---|---|
| Cases | 10 task cases (9 from the first scenarios pass, plus `recovery-on-timer-sync-run` after review 2). Also 19 existing backend functional tests updated, 2 new scheduler tests, and 5 UI test files updated for the navigation fix. |
| Size | +1,198 −134 lines. The task file is +912. |
| Style | Shinobu v3 `cases` array of one-sentence Gherkin scenarios. The case `recovery-on-sync-run` is one sentence with 4 Givens and 4 Thens. |
| Level | The real Hono app, routes and SQLite (`:memory:`). Only `analyzeTranscript` is mocked, behind gates the test opens and closes. UI cases render `PatientDetail` with `fetch` routed to `app.request`. |
| Coverage | Pending before analysis (upload, assign), serial order with a failing first analysis, deleted while queued and while running, server-start recovery, manual and timer recovery, failed never auto-retried, retry 404/409, the Retry button and its refusal message, upload confirmation |
| Gaps | No case for "a session without a patient is refused". No case that assign goes through the same queue as upload, which is why the bypass passed. No case for the startup sync run. The upload case can't see navigation. The test file is not linted: `biome.json` includes `test/**` but not `tests/**`. |
| Pass on merged `main` | `test:task`: **89/90, 1 failure** in another task's file, caused by this task (§3.4). Backend 176/176, ui 133/133. |

What went wrong with the tests, in order:
- **During red/green, each case ran only on its own** (`run_one`). The 19 existing backend functional tests that this task broke were never run. They surfaced only when red-refactor ran `pnpm test:all`.
- **`test:all` hid them one step longer.** It is `pnpm -r test && pnpm test:functional && pnpm test:task`. At 16:44 the backend unit stage crashed first (stop 2), so the functional stage, where the 19 failures lived, never ran in green-refactor's check.
- **The server-start case mocked `@hono/node-server` by its bare name,** which doesn't resolve from the workspace root. So the mock never applied: every run of that case **opened a real server on port 8008** and left it listening in the test process. It passed only while the port was free. Review 1 failed because a jung dev server held 8008 at 21:21.
- **`recovery-on-timer-sync-run` passed alone and failed every time in the full task run** (3 of 3, checked by the parent). The cause was the retry bug: the previous case's Retry click queued an extra analysis whose gate never opened, and the serial queue stalled behind it.
- **The upload case passed a no-op `onSessionUploaded`,** so it tested a stand-in for the app and could not see the navigation bug. The fix moved the check into App-level tests (`App.test.tsx`, `App.functional.test.tsx`).

### 3.4 Correctness against the task text and the spec

The spec file was deleted by the archive step (`current-task/specs/analysis-queue-new.json`), and no copy is in the archive. It was rebuilt here from the spec sheep's own write (subagent `a71ecf67`, 16:32 UTC). Its 15 requirements, checked against `1d3550c`:

| Requirement | First scenarios pass (9) | Merged code |
|---|---|---|
| `queue-single-entry` | Partly: upload and assign answer at once, but nothing checks they share a queue | Met (after the parent's 21:16 change and the Opus refactor) |
| `queue-serial` | `queue-serial-in-order` | Met |
| `queue-no-duplicates` | Within `recovery-on-sync-run` | Met |
| `queue-requires-patient` | **None** | **Partly:** skipped on its turn, not refused when queued |
| `queue-outcome` | `queue-serial-in-order` (first analysis fails, the next still runs) | Met |
| `queue-deleted-meanwhile` | `queue-skips-deleted-sessions` | Met |
| `upload-returns-queued` | `upload-returns-pending` | Met |
| `inbox-assign-returns-queued` | `inbox-assign-returns-pending` | Met |
| `upload-ui-nonblocking` | `upload-page-confirmation`, against a stub | Met only after the parent's 11:26 fix |
| `inbox-ui-queued` | None; the Inbox already treated a 200 as assigned | Met (unchanged code) |
| `recovery-startup` | `recovery-on-server-start` | Met |
| `recovery-sync-run` | **Manual sync only.** Timer added after review 2; startup sync run never got a scenario. | Met after the parent's 11:29 gap fix, covered by 2 new scheduler tests |
| `failed-not-auto-retried` | In both recovery cases | Met |
| `retry-endpoint` | `retry-endpoint-requeues-failed` | Met (after the ad-hoc green fix) |
| `retry-ui` | `retry-button-on-failed-cards` | Met |

The spec's acceptance list also says "Backend and UI test suites and lint pass". **On merged `main` they don't.**
- `tests/referral-partners.test.tsx` (billing, task `billing-payers`) reached `main` that evening (`11a671a` at 21:12 and `a391248` at 21:43 UTC on 12-07), while this task was in its refactors and reviews. Its helper uploads a session and reads billing straight away. Billing counts only `complete` sessions, and uploads are now queued, so the "Previous week" total reads € 0,00.
- It passes on `main` before the merge (`5535804`, 76/76) and fails on `1d3550c` (2 of 2 runs).
- Sync merged `origin/main` "with no conflicts", but nothing ran the suite after that merge. Review 3 had passed at 21:49 on the pre-merge tree. So **integrate pushed a red `main`.**

A side finding from the same check: the first `pnpm test:all` in a fresh copy of `1d3550c` crashed in `openDb` with the same `SQLITE_READONLY_DBMOVED` and disk I/O errors as stop 2, and later runs didn't. That is a race in jung's own tests, not load from another pipeline (§4.3 stop 2).

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11 (judged on feature commit `a61c9ac`, base `b3f8449`)

| Dimension | Shinobu 1.0 (`a61c9ac`) |
|---|---:|
| Architecture & Fit (1–5) | 3 |
| Correctness & Robustness (1–5) | 3 |
| **Code Quality (avg)** | **3.0** |
| Clarity & Simplicity (1–5) | 4 |
| Test Clarity & Maintainability (1–5) | 3 |
| **Readability (avg)** | **3.5** |
| **Overall (avg)** | **3.3** |

**Reasoning & evidence:**
- **Shinobu 1.0 (`a61c9ac`):**
  - *Architecture & Fit (3):* `backend/src/routes/analysis-queue.ts` (59 lines) is a clean promise-chain queue, and per-card `retryErrors` in `ExpandableResultCard`'s `footer` (`PatientDetail.tsx`) is well-placed. However, it breaks repository layering by putting raw SQL in `analysis-queue.ts` (`recoverPendingAnalyses`) and in `sessions-route.ts` (`POST /api/sessions/:id/retry` instead of a helper in `db/db.ts`), and duplicates crash recovery across `routes/sync-route.ts` and `sync/sync-scheduler.ts` (adding an `afterRun` option) instead of hooking once into `runSessionSync` in `sync-operation.ts`.
  - *Correctness & Robustness (3):* `queueAnalysis(id: number): void` in `analysis-queue.ts` does not refuse sessions without a patient at enqueue time — it silently accepts any ID into `queuedIds` and chains it onto `tail`, only skipping it later in `analyzeIfPending`. `PatientDetail.tsx` still renders `{uploading && <p ...>Uploading…</p>}` instead of dropping it, and calls `loadSessions()` without `await`/`.catch()` in `handleRetry` and `handleUpload`. `POST /api/sync` calls `recoverPendingAnalyses()` unguarded, and `POST /api/sessions/:id/retry` performs its check-and-update outside a transaction.
  - *Clarity & Simplicity (4):* `analysis-queue.ts` (59 lines) is remarkably simple and easy to follow, and `PatientDetail.tsx` is clean; slightly offset by the unnecessary `afterRun` plumbing in `sync-scheduler.ts` and inline SQL in `sessions-route.ts`.
  - *Test Clarity & Maintainability (3):* `tests/analysis-queue-new.test.tsx` (912 lines) uses a `cases` array of long 60–90 line monolithic scenarios and relies heavily on arbitrary sleeps (`sleep(150)` ~11 times, `sleep(500)` twice, plus `sleep(10)` polling loops). On the positive side, existing test updates (e.g., `session-delete.functional.test.ts` with `sendWithHeldAnalysis` and `settleAnalyses`) are clean and preserve assertions.

---

## 4. Time, tokens and stops

### 4.1 Active time

**Method** (as Test Run 1 §4.1):
- The two parent files are merged and de-duplicated by uuid.
- Turns are split at real user messages. Each turn runs from the user message to the last entry before the next one.
- Every `AskUserQuestion` wait (tool_use → tool_result) is subtracted.
- The usage-limit stall and the overnight gap fall between turns, so they drop out.
- Sheep run inside the parent's turns, so nothing is double-counted.

**Excluded:** everything after integrate's report at 11:38:45 (the `project-jung:1` cancel and the handoff for this report).

| Phase | Window (UTC) | Active (min) | Waits removed (min) | Cost |
|---|---|---:|---:|---:|
| 1. Start + spec + scenarios | 12-07 16:26–16:34 | 4.4 | 3.0 | $1.07 |
| 2. Red/green ×9 | 16:34–16:44 | 10.3 | – | $3.81 |
| 3. Refactor stops, 19-test fix, red-refactor | 16:44–21:22 | 9.5 | 10.4 | $3.12 |
| 4. Reviews 1–2 + port fix | 21:22–21:28 | 4.1 | 2.2 | $0.86 |
| 5. Timer scenario, ad-hoc green, refactors, review 3 | 21:28–21:50 | 11.4 | 10.0 | $3.07 |
| 6. Acceptance + refused sync | 21:50–21:56 | 0.2 | 6.5 | $0.21 |
| 7. Opus refactor + UI and gap fixes (outside the pipeline) | 12-08 10:01–11:31 | 14.4 | 73.4 | $3.84 |
| 8. Sync, archive, sync, integrate | 11:31–11:38 | 2.8 | – | $1.46 |
| **Total** | | **≈57.2** | 105.5 | **$17.43** |

The user spent 105 min answering 10 questions, 73 of them on the upload-bug question, overnight.

### 4.2 Tokens and cost

**Method:**
- Sum `message.usage` over the 75 in-run transcripts, de-duplicated by `message.id`.
- Sonnet 5.5 list prices: $2 per M input, $10 per M output, $0.10 per M cache read; cache writes $2.50 per M (5-minute) or $4 per M (1-hour). This is Test Run 1's table.
- Opus 5.5 list prices, for the one Opus agent: $4 / $20, cache read $0.20, cache writes $5 / $8.
- These are API-equivalent figures, not plan billing.

| | Tokens |
|---|---:|
| Input | 1,246 |
| Output | 298,120 |
| Cache read | 39.32 M |
| Cache write | 3.10 M |
| **Cost** | **$17.43** |

**By role:**

| Role | Spawns | Wall (min) | Cost |
|---|---:|---:|---:|
| parent | – | – | $3.74 |
| loop red | 10 | 6.6 | $2.39 |
| shinobu | 13 | 36.2 | $2.19 |
| **Opus refactor (outside)** | 1 | 6.3 | **$1.97** |
| loop green | 10 | 4.2 | $1.74 |
| **status** | 18 | 2.8 | **$1.52 (9%)** |
| red-refactor | 5 | 6.9 | $1.36 |
| review | 3 | 4.0 | $0.75 |
| green-refactor | 3 | 2.3 | $0.40 |
| **ad-hoc green (outside)** | 1 | 1.9 | **$0.29** |
| scenarios | 2 | 0.7 | $0.23 |
| spec | 1 | 0.9 | $0.23 |
| archive | 1 | 0.5 | $0.19 |
| start | 2 | 1.0 | $0.18 |
| sync | 2 | 0.5 | $0.17 |
| integrate | 1 | 0.2 | $0.09 |

Wall time runs from each transcript's first to last timestamp, so nested agents overlap.

Excluded (after integrate): the `black-sheep-cancel-worktree` run for `project-jung:1` ($0.07) and the parent's handoff work ($0.70).

**Work outside the pipeline: $4.64, 27% of the run.**

| Outside work | Cost |
|---|---:|
| Opus refactor agent | $1.97 |
| Parent: Opus spawn and check, UI bug fix, 2 gap fixes (12-08 10:01–11:31) | $1.86 |
| Parent: 19 backend tests (21:16–21:18) | $0.38 |
| Ad-hoc green sheep | $0.29 |
| Parent: port fix (21:25–21:26) | $0.10 |
| Parent: timer case run 3× (21:31) | $0.04 |

Each subagent's `<usage>` block in its task notification gives the same picture: for example, red-refactor at 21:18 used 27 k output tokens and the Opus agent 34 k.

### 4.3 Every stop

| # | UTC | Who stopped | Why | Within the rules? | Avoidable? |
|---|---|---|---|---|---|
| 1 | 12-07 16:27 | start | Slug `2.12-new` has dots, and `analysis-queue` is taken | Yes | Yes: Shinobu could derive a valid slug (`2-12-new`) and say so |
| 2 | 16:44 | green-refactor | `test:all` red before any edit: 4 backend DB unit files (`billing`, `db`, `inbox-assign`, `madrid-time`) crashed in `openDb` at module load (`SQLITE_READONLY_DBMOVED`, disk I/O error). They passed 3 min later. | Yes: refactors may not retry | Yes. A race in jung's tests: `db.ts` opens `backend/data/jung.db` at import, and `tsx --test` loads those files in parallel. It reproduced on the first `test:all` in a fresh copy of `1d3550c`, and not after. One retry would have passed. |
| 3 | 16:47 | red-refactor | 19 backend functional tests fail in 9 files, broken by this task's own change | Yes | Yes: a full-suite check at green would have caught them 13 min earlier, inside the loop |
| 4 | 17:08 | – | **Usage limit** (monthly spend limit, shared with Test Run 1's pipeline). Stalled until 21:10. | – | Partly |
| 5 | 21:11 | red-refactor | Same 19 failures. The user had said "Tests fixed, try again" at 17:08, but the only side session that ran in between (`2aab9a33`, 16:56–17:04) made Test Run 1's `app-load` change. Nothing had touched the 19 tests, and the handoff for them was never used. | Yes | Yes: Shinobu passed "tests fixed" to red-refactor twice without checking the tree or `git status` |
| 6 | 21:23 | review | `EADDRINUSE :::8008` from the server mock that never applied | Yes | Yes: the case had opened a real port since red |
| 7 | 21:28 | review | Timer sync runs don't re-queue: a spec requirement half built | Yes | Yes: the scenarios missed it, and review 1 missed it too |
| 8 | 21:31 | green-refactor | The new timer case fails in the full task run, 3 of 3 | Yes | Yes: caused by the retry bug, which a full-suite run at green (or a retry assertion) would have exposed |
| 9 | 21:40 | Shinobu | Can't run green again for a case marked done: `loop.py run` only runs pending cases, and green runs one case alone, where it passes | Yes | Yes: a gap in the pipeline |
| 10 | 21:56 | Shinobu | Refused a sync yes the parent had paraphrased ("the user said 'Yes, sync'") | Yes | No: the consent rule working as meant. But the user had answered the parent's own sync question, so the rule cost a round trip here. |
| 11 | 12-08 11:33 | Shinobu | A second consent, for the second sync (the archive commit) | Yes | Yes: the archive commit could ride on the first yes; the user answered "do everything up to close" |

**Interventions by the user and outside agents:**

| UTC | Who | What | Effect |
|---|---|---|---|
| 12-07 16:46 | user | Chose "Skip green refactor" at stop 2 | The flake was skipped, but so was the step |
| 16:51 | user | Asked for a handoff to fix the 19 tests "in a new session" | Parent wrote `docs/tasks/2026-12-07-jung-analysis-queue-new-backend-tests-handoff.md`, never used, deleted 12-08 |
| 17:08 | user | "Tests fixed, try again" | Not true for these tests (stop 5) |
| 21:16–21:18 | parent | Rewrote 19 backend tests; added `analysisQueueIdle()` and `settleAnalyses()`; **routed Inbox assign through the queue** | A product change made outside any scenario |
| 21:25 | parent | Fixed the server mock to the real `@hono/node-server` entry path | Review 2 confirmed it |
| 21:42–21:44 | ad-hoc green sheep | Found and fixed the retry bug | Product change, no new scenario |
| 12-08 10:01 | user | "NO SHINOBU, do it yourself…", withdrawn after 9 s | The conversation forks |
| 10:06–10:12 | Opus agent | Refactored the queue into `analysis-queue.ts` and the tests; found the UI bug and 2 gaps | 6.3 min, $1.97 |
| 11:26 | parent | Fixed the UI bug and 5 UI test files | |
| 11:29–11:30 | parent | Fixed the 2 gaps; 2 new scheduler tests | |

That makes **11 stops, 9 of them avoidable** (one more partly), plus 10 interventions, 7 of which changed code. Fewer-stops removed every red/green stop again. Every stop came from start, the refactors, review, the loop's limits or consent.

---

## 5. Root causes

1. **No full-suite gate at red/green.** *(Stops 3, 5, 8; the 19-test fix; the retry bug.)*
   - Red and green run one case (`run_one`). The task changed a contract every caller relied on: analysis became asynchronous. 19 existing tests broke and no step inside the loop could see it.
   - The retry bug also passed its own case and broke only a later one.
   - Test Run 1 gated the refactors on the full suite, which is where both problems finally surfaced. This run shows the gap under that gate: the refactors find regressions but are not allowed to fix them, so every one became a stop.
2. **No design step; building by smallest change per case.** *(Assign bypass, retry bug, closures per caller.)* Green #1 queued upload; assign got its own `void analyzeSession`; retry reused the nearest function to hand (`recoverPendingAnalyses`). The single queue the task asks for was assembled later by the parent and an Opus agent. *Repeats Test Run 1 cause 1.*
3. **Tests that stand in for the real app.** A no-op `onSessionUploaded` hid the navigation bug. A bare-name mock leaked a real port. *Repeats Test Run 1 cause 2.*
4. **Review checks the diff against the scenarios, not the product.** Review 1 said the code "matches the spec" with only two recovery triggers built. All three reviews passed the upload confirmation that no user could see. Review found the trigger gap only on its second pass, and the UI bug never.
5. **Scenario coverage of the spec is not checked.** The first scenarios pass covered 2 of 4 recovery triggers (server start, manual sync), and no scenario covered `queue-requires-patient` or assign going through the queue. Nothing compares requirement ids against scenarios.
6. **`loop.py` has no path for a done case that fails in the full run.** The only ways out were an ad-hoc sheep outside the pipeline, or a new scenario to say "this case passes after the others".
7. **Handoffs and claims aren't verified.** "Tests fixed" was passed on twice. One `git status` or one suite run would have shown nothing had changed. The 4 h stall hid the cost, but the second spawn at 21:10 paid for it.
8. **Nothing runs after the last change.** Review 3 passed at 21:49. The Opus refactor, the UI fix, the gap fixes and the merge of `origin/main` all came after it. Sync committed them, and integrate pushed `main`, with no review and no test run. `main` is red. Sync's consent covered "the worktree", not what was in it.
9. **The archive loses records.** It deleted the spec and kept no copy. Review verdicts were never saved ("relayed in chat only"). Its report credits red/green with `analysis-queue.ts`, which the Opus agent wrote. It doesn't mention the outside work at all.
10. **Shared machine, shared account.** Stop 2 was jung's own test race, not load. But both pipelines drew on one monthly spend limit, so the stall at stop 4 hit both. *Test Run 1 cause 4 blamed load from this run; this run's evidence for the DB crash points to the race instead.*
11. **The task source isn't updated.** 2.12 still says "Not started" on `main`. *Related to Test Run 1 cause 7: nothing reads or writes the task source after start.*

---

## 6. What happened outside the pipeline

| Actor | What it did | What the pipeline would have shipped without it |
|---|---|---|
| Parent, 12-07 21:16 | Rewrote 19 backend functional tests; added the queue-idle hook; moved Inbox assign onto the queue | A red full suite: the task could not pass red-refactor. Assign would still bypass the queue. |
| Parent, 21:25 | Pointed the server mock at the real module | A task test that opens port 8008 on every run and fails whenever it's taken |
| Ad-hoc green sheep, 21:42 | Retry queues only its own session | A Retry button that re-analyzes every pending session; a full task run red 3 of 3 |
| Opus agent, 12-08 10:06 | One `queueAnalysis(id)` in its own module; shared test setup that drains the queue after every case; an extra retry assertion; found the UI bug and 2 gaps | Duplicated queue closures in the route file; the bugs below unseen |
| Parent, 11:26 | Upload stays on the patient page | **The task's headline UI change, invisible in the app** |
| Parent, 11:29 | Startup sync run re-queues; recovery errors caught | Recovery on 3 of 4 triggers; an unhandled rejection on a timer-run error |

**Share of the final diff from outside the pipeline.** There are no intermediate commits, so this uses the `git diff --stat` snapshots that each sheep printed:
- After red/green (16:44), the tracked diff was 5 files, +134 −17, plus the untracked task test file.
- After the parent's 19-test fix (21:18) it was 15 files, +284 −60. Before the Opus agent (10:06) it was 16 files, +294 −64. At sync it was 23 files, +408 −177.
- By that count, the pipeline wrote about **150 of the 585 changed lines in tracked files (≈25%)**. Outside work wrote or rewrote the rest.
- By file, **18 of the 25 files** entered the diff only through outside work: the 10 backend functional tests, the 5 UI test files, `App.tsx`, `test/backendHelpers.ts` (red-refactor added to it later) and `analysis-queue.ts`. Those 18 hold 482 of the 1,556 changed lines (31%).
- The 7 files the pipeline started (the task test file and 6 feature files) were all edited afterwards by outside work too.

---

## 7. Follow-ups (proposals; not decided)

Ranked by how much of this run each would have saved. "TR1" marks the matching Test Run 1 §7 proposal.

1. **Run the full suite inside the loop, and let green fix what it breaks.** After each green, or at least after the last one, run `run_all` (with one retry for flakes) and send regressions back to green rather than to the user. That would have caught the 19 tests and the retry bug inside the loop, removing stops 3, 5 and 8 and two outside interventions. *New. It extends TR1 #4: there the advice was to scope the refactor gate; here the gap is that nothing before the refactors runs the suite at all.*
2. **Re-check after the last change, before integrate.** Run `run_all` after sync's merge of `main`, and re-review whenever the tree changed after the last review. This would have stopped a red `main`. *New.*
3. **A design step before the first red.** Name the one queue, its callers and the contract change up front. That removes the assign bypass and the retry shortcut, and most of the Opus refactor. *Strengthens TR1 #1.*
4. **A spec-to-scenario coverage check.** Map each requirement id to at least one scenario before red, so review isn't the first to find a missing trigger. Would have caught stop 7 and the startup-run gap. *New.*
5. **A `loop.py` path to re-open a done case,** running green with the full command for that case. Removes stop 9 and the ad-hoc sheep. *New.*
6. **Tests must assert what the user sees.** A UI case should render from `App`, not a component with stubbed callbacks. A mock should be shown to apply (no real port). *Strengthens TR1 #2 (cause 2).*
7. **Verify claims before acting on them.** When the user says something was fixed elsewhere, Shinobu checks `git status` and the commit before spawning. Removes stop 5's second spawn. *New.*
8. **Make the archive keep records:** copy the spec, save each review verdict, and record work done outside the pipeline. *New; the archive sheep suggested the same.*
9. **Retry once before stopping in the refactors.** Stop 2 was a one-off race. *Repeats TR1 #4.*
10. **Fold status updates into `loop.py` / Shinobu as a script call.** 18 `sheep-status` spawns cost $1.52 (9%). *Repeats TR1 #5.*
11. **Mark the task Done in the task source at integrate.** *Related to TR1 #2.*
12. **Smaller consent rules:** accept a yes the parent collected through its own question, and let the archive commit ride on the first sync's yes. Removes stops 10–11. *Extends TR1 #6.*

Outside Shinobu, for jung: fix the `openDb` race (set `JUNG_DB_PATH` for unit tests, or don't open the default database at import), add `tests/**` to Biome, fix `tests/referral-partners.test.tsx` to wait for the queue, and give the confirmation `role="status"`.

---

## 8. Method and sources

| What | Where |
|------|-------|
| Parent transcripts | `~/.claude/projects/-home-castlemill-repositories-shinobu/e6b245df-d1da-4341-8eeb-866288bec5a6.jsonl` and `…/1c8faf8a-2bc8-4be2-8692-d7193ca0de61.jsonl`. The second contains the first up to 12-07 21:56:26 UTC; de-duplicated by uuid. |
| Subagents | `…/e6b245df-…/subagents/` (41) and `…/1c8faf8a-…/subagents/` (13), with `.meta.json` giving `agentType`. The 12-08 11:41 `black-sheep-cancel-worktree` is excluded from totals. Copies of the task output under `/tmp/claude-1000/-home-castlemill-repositories-shinobu/` were copied to the session scratchpad before analysis. |
| `loop.py` sheep | 20 top-level transcripts whose `cwd` is `worktrees/project-jung-analysis-queue-new` and whose first prompt is the `# Sheep red` / `# Sheep green` skill body: 18 at 16:34–16:44 UTC (9 pairs) and 2 at 21:29–21:30 (the timer case). The draft's "22 match" counted two transcripts that only mention the path: the parent itself and the user's side session `2aab9a33`. |
| Side sessions | `2aab9a33` (16:56–17:04 and 21:19, Test Run 1's `app-load` change, applied to this worktree too) and `32e2bc75` (16:29–16:40, Shinobu worktree clean-up). Neither touched the 19 tests. |
| Spec (deleted) | Rebuilt from the heredoc in spec sheep `a71ecf67`'s Bash call at 16:32 UTC |
| Task archive | `projects/project-jung/docs/archive/analysis-queue-new/` (`report.md`, `report.json`, `scenarios.json`) |
| Status | `worktrees/project-jung-analysis-queue-new/current-task/status.json`: at the time of writing, `current_step: integrate`, `next_step: close` |
| Code | `git -C projects/project-jung`: base `b3f8449`, feature `a61c9ac`, merge `660d267`, archive `02c3727`, `main` `1d3550c`, pre-merge `main` `5535804`. Read with `git show` / `git diff` only. |
| Checks | Biome, typecheck and `pnpm test:all` (3 runs) on a throwaway `git worktree add --detach` copy of `1d3550c` under `worktrees/`, and the billing task file on `5535804` in the same copy. The copy was removed afterwards. |
| Overlap with Test Run 1 | The 18 sheep in `project-jung-analysis-queue-new` at 16:34–16:44 UTC belong to this run. Test Run 1 excluded them, and this run includes them. |
| LLM judge (retroactive, 2026-12-11) | Scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Judged on `b3f8449..a61c9ac` (the feature branch commit, prior to merge `1d3550c`, which includes the outside-pipeline Opus refactor and parent fixes); anonymized and shuffled into the 2.12 batch (`Candidate 7`). Raw outputs under `~/repositories/shinobu-test-runs/retro-judge/outputs/`. |

**Limits:**
- There is no baseline: no direct session built 2.12 from the same start.
- The conversation forked once (§2). No work was lost, but the first file's last two entries are not in the second.
- Some outside work happened inside the same parent turns as pipeline relays. It is attributed by time window, so its cost is approximate.
- Line attribution (§6) comes from `--stat` snapshots, not from a replay, so it is an estimate.
- Active time includes tool runtime, so the red/green phase carries load from Test Run 1's pipeline, running at the same time.
- Costs are list-price equivalents.
- One task is one data point.
