# Test Run 9 report: Shinobu B with the new `red` and task-format rules, on jung 2.12 `analysis-queue`

Date: 2026-12-12, 00:16 → 00:35 UTC. A B-only rerun of Test Run 8 with Shinobu at `f87460b`. The task, base commit (`e9c45f5`), model (`claude-sonnet-5-5`, medium effort, bypass permissions), settled plan (`tr8/2.12-plan.md`) and start prompt are the same as in Run 8.

**What changed since Run 8 (`f87460b`):**
- Red writes the task test file as one `describe` per scenario with small `it`s, and must not wait with `sleep` or `setTimeout`.
- Red picks UI elements by role and accessible name, not by CSS selectors.
- Plan and red search for old tests from the repository root, including the root `tests/` folder that Run 8 skipped.

**A first attempt was thrown away.** A first B session hit the account's monthly spend limit during red. Its task was cancelled with `black-sheep-cancel-worktree` (nothing had been pushed) and B was restarted from scratch. Only the second session is measured.

**Human verdict:** "Not better and cost more money, it seems the only improvement is the sleep wait line." Headline: **the test file follows the new rules: no sleeps, 8 `describe`s, and no `it` over 32 lines (Run 8's longest was 110). Plan and red found `referral-partners`, Run 8's miss, but missed `ui/src/App.test.tsx` instead. The judge's Test Clarity score stayed at 3 and Overall at 4.0, so the success bar was not met. Breaks caught rose from 12 to 13 of 15, and probe failures went from 5 to 6. Red cost $0.57 more and took 2.6 min longer than in Run 8.**

## 1. Summary

| | **TR9 B** | TR8 B | TR6 B |
|---|---:|---:|---:|
| **Cost, without start and plan** | **$3.28** | $2.64 | $2.51 |
| **Active time, without start and plan** (min) | **17.9** | 13.6 | 16.2 |
| Cost / time, whole run | $3.72 / 18.8 | $3.09 / 14.5 | $2.88 / 17.1 |
| API calls | 127 | 107 | 127 |
| Sheep / review rounds | 7 / 1 | 7 / 1 | 7 / 1 |
| Scenarios / red's cases | 8 / 31 (28 `it`s, 8 `describe`s) | 8 / 8 | 7 / 7 |
| First red: time, output tokens | 664 s, 74,239 | 490 s, 61,139 | 352 s, 37,443 |
| Old test files red missed | **1** (`ui/src/App.test.tsx`) | 1 (`tests/referral-partners.test.tsx`) | 7 |
| Handback (red, then green again) | $0.30 · 2.6 min | $0.24 · 1.5 min | $0.60 · 4.8 min |
| Breaks caught, of 15 | **13** | 12 | 13 |
| Probe failures, of 18 (P8 not counted) | 6 | 5 | 7 |
| `pnpm test:all` / check / typecheck | green ×2 / old warning only / clean | green / old warning only / clean | green / 2 new `any` warnings / clean |
| Task test file: lines, longest `it`, `sleep` waits | 875, 32 lines, **0** | 754, 110 lines, 4 | – |
| Feature / test lines | +189 −38 / +1,271 −127 | +198 −44 / +1,058 −135 | +259 −45 / +928 −101 |
| LLM judge — Code Quality (1–5) | 4.0 | 4.0 | 3.5 |
| LLM judge — Readability (1–5) | 4.0 | 4.0 | 4.0 |
| LLM judge — Test Clarity & Maintainability (1–5) | **3** | 3 | – |
| LLM judge — Overall (1–5) | **4.0** | 4.0 | 3.8 |

Cost by phase: start and plan $0.44, red $2.17, green $0.46, red handback $0.20, green again $0.10, refactor $0.17, review $0.19. Costs are list-price equivalents. Phases are cut at each sheep's start, so the parent's turns between sheep count toward the phase before.

**Success bar (from the handoff) vs TR8 B:**

| Criterion | Bar | TR9 B | Met? |
|---|---|---|---|
| Test Clarity & Maintainability | ≥ 4/5 | 3 | no |
| Overall | ≥ 4.3/5 | 4.0 | no |
| `sleep`/`setTimeout` waits in the task test file | 0 | 0 | **yes** |
| Old test files missed by red | 0, including `referral-partners` | 1 (`App.test.tsx`); `referral-partners` found | no |

## 2. Did the changes work?

**Plan: the root-folder search worked.**
- It listed old tests with `git ls-files | grep test` from the repository root, then read the candidates. That found `tests/referral-partners.test.tsx` and `tests/patient-list-sort.test.tsx`, so Run 8's miss is gone.
- The spec has 8 scenarios, each with a `Tests to update` row (two say `none found`). It names 21 old test files, against 14 in the settled plan. It is 1,131 words.
- **It did not list `ui/src/App.test.tsx`.** That test walks patient → upload → session detail and expects the jump to the session page that S6 removes. It never calls the upload API, since it goes through the fake API, so a search for upload and assign calls doesn't find it.
- It took 44 s and $0.25 for the sheep itself.

**Red: the new rules show in the test file; the search still missed one file.**
- The task test file has one `describe` per scenario and 28 small `it`s, 31 cases in all (a `test.each` covers three sync triggers). The longest `it` is 32 lines and the median 17; in Run 8 one `it` per scenario ran up to 110 lines.
- **No `sleep` or `setTimeout` waits.** It waits with fake timers and a `flush()` helper that lets promises settle through `setImmediate`. UI elements are picked by role and name ("Retry", headings, `role="alert"`).
- It updated 18 old test files, plus the shared helpers `test/backendHelpers.ts` (`waitForAnalysis`) and `test/fakeApi.ts` (pending uploads, `finishAnalyses`, a retry endpoint). It read `referral-partners.test.tsx` itself instead of dismissing it from a `grep | head`, as in Run 8.
- **The miss: `ui/src/App.test.tsx`.** Red read `App.tsx` but never opened `App.test.tsx`. Like Run 8's miss, it couldn't fail before the code existed: uploads still jump to the session page until green changes them.
- **It saw the second handback coming and passed it on.** It noted that the old `PatientDetail` tests still pass `onSessionUploaded`, and that `check` would flag them if green dropped the prop. It left them as they were.
- First red was again the most expensive step: 664 s and 74,239 output tokens, against 490 s and 61,139 in Run 8. It made 59 tool calls, 22 of them searches. It wrote 31 cases instead of 8, which is most of the extra cost.
- No `git stash`.

**Handback: small, about as in Run 8.** Green handed back two exact causes: `PatientDetail.test.tsx` passes the removed prop (typecheck error TS2322), and `App.test.tsx` expects the old jump. Red fixed both, and also removed the prop from `PatientDetail.functional.test.tsx`, in 1.5 min. Green finished in another minute. Together: $0.30 and 2.6 min, against $0.24 and 1.5 min in Run 8.

**Review: same habits as before.**
- It read `spec.md` and `log.md` before the code, as in every run.
- It wrote that the old tests changed are the ones under `Tests to update` plus `App.test.tsx`, and that no check was weakened. **It again never looked at a test file's diff.** It read only the feature code's diff and the list of test names.
- It took 51 s and $0.14 for the sheep itself. It found three small issues (below), none of them among the probe failures.

## 3. Quality

`test:all` passed twice in a fresh clone, `check` shows only the old warning in `backend/scripts/therapist-analysis.ts`, and `typecheck` is clean. The task test file runs in about 3.5 s (Run 8: 1.9 s), measured while the breaks were running in another copy.

**Breaks: 13 of 15 caught.**
- **M3 and M4 survived,** as in Runs 6 and 8. The worker no longer re-checks a session when its job starts, or it accepts a session without a patient. Nothing in this code can queue a session that breaks those rules, so no test can tell.
- **M6, removing the startup recovery call, is now caught.** It survived in Run 8. The S4 startup case imports `index.ts` with the server and scheduler mocked and checks that a left-pending session is analysed.
- Of the extra session-page breaks, X17 (no polling) and X18 (no Retry button) are caught. X18 first matched twice and ran again with a tighter pattern. **X19 survived:** removing the session page's "Retry failed" alert breaks no test. The failed-retry case covers only the patient page. Run 8 caught X19.

**Probes: 6 of 18 fail**, not counting P8, which expects a different return shape from enqueue. The probe file looks for `requeuePendingSessions`; this run's function is `queuePendingSessions`, so it ran with that one name changed.
- **P6 now passes:** recovery skips an unreadable pending row and goes on with the others. It failed in Run 8.
- **U4, three ways:** a network error while polling, on the patient page or the session page, gives an unhandled rejection. A 500 response with a JSON body blanks the patient page. Run 8 failed only the last. Review noted the missing `try/catch` on the session page as minor.
- **U5:** a double-click on Retry shows an error after a retry that worked.
- **U6:** if the upload is stored but the list refresh fails, the page says the upload failed.
- **U7:** the "Uploaded!" message isn't announced to screen readers (no `role="status"`).

The code is small: a 50-line queue module (`backend/src/routes/analysis-queue.ts`), `retrySession` in `db.ts` with a transaction and a refusal table in the route, and polling written inline in each page. Review's notes: a pending session with no therapy type is skipped and stays `pending`; the session page's polling has no `try/catch`; `queuePendingSessions(database)` takes a database the worker ignores.

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes

| Dimension | TR9 B (split) | TR8 B (split) |
|---|---:|---:|
| Architecture & Fit (1–5) | 4 | 4 |
| Correctness & Robustness (1–5) | 4 | 4 |
| **Code Quality (avg)** | **4.0** | 4.0 |
| Clarity & Simplicity (1–5) | 5 | 5 |
| Test Clarity & Maintainability (1–5) | 3 | 3 |
| **Readability (avg)** | **4.0** | 4.0 |
| **Overall (avg)** | **4.0** | 4.0 |

**Reasoning & evidence (TR9 B, from the judge):**
- *Architecture & Fit (4):* Follows the repository's patterns: `retrySession` and `RetryResult` in `db.ts` use `database.transaction`, `RETRY_REFUSALS` mirrors `ASSIGN_REFUSALS` in `sessions-route.ts`, and `queuePendingSessions()` runs only from `index.ts` and `sync-operation.ts`, which keeps `app.ts` safe to import. Blemishes: the queue module sits under `routes/`, so `sync/` imports from `../routes/`; it embeds a raw `SELECT` instead of a `db.ts` helper; and `queuePendingSessions(database)` takes a database that `enqueueAnalysis` and `work` ignore.
- *Correctness & Robustness (4):* A first-in-first-out queue (`waiting`, `known`, `working`) with no parallel calls and no double queueing. It re-reads each session before analysing it and catches errors per session. `retrySession` checks and flips the status atomically, and sync wraps recovery in `try/catch`. Rough edges: the session page's 3-second polling has no `try/catch` and no guard against a stale `sessionId`; `PatientDetail.tsx` shares one `error` state between upload and retry, and nothing stops a double-click on Retry.
- *Clarity & Simplicity (5):* The production code is lean and reads easily on a first pass: a 50-line queue module with crisp names and flat control flow, and small diffs in `sessions-route.ts`, `db.ts`, `PatientDetail.tsx` and `SessionDetail.tsx`.
- *Test Clarity & Maintainability (3):* The updates to old tests (`waitForAnalysis`, `seedSession`/`finishAnalyses`, the route and UI functional tests) are minimal and keep their assertions. The new tests drive the real app and UI with fake timers rather than fixed sleeps. Against that: the 875-line task file mixes backend, sync, startup and UI suites with about 230 lines of setup code; it duplicates the `drainQueue` helper from `session-delete.functional.test.ts`; it mocks an internal `node_modules` path (`@hono/node-server/dist/index.mjs`); and `sync-operation.test.ts` patches `db.prepare` with a regex on the SQL text.

**What moved and what didn't.** The judge no longer cites long `it` blocks or `sleep` waits, which were two of its three complaints in Run 8. The third, mocking an internal path, is still there. It now weighs the file's size, its mix of suites and its setup code instead. It also counts the `db.prepare` patch in an old test, `sync-operation.test.ts`, which red added. The score didn't move.

## 4. Rules

- **The new red rules held:** `describe` per scenario, small `it`s, no sleeps, role-based selectors. The judge noticed the change but still gave 3.
- **What still costs Test Clarity points:** one task file for backend, sync, startup and UI (875 lines, about 230 of setup), helpers copied rather than shared, an internal-path mock, and a SQL-regex spy. A rule could say to put shared waits in `test/` helpers, and to stub the server and scheduler through the project's own seams, not `node_modules` paths.
- **The old-test search still misses tests that reach a behaviour through the UI or the fake API.** Searching for upload and assign calls doesn't find `App.test.tsx`, which only clicks through the pages. A rule could ask plan and red to also search for the UI texts and navigation the task changes ("Uploading…", the jump to the session page).
- **Red passed on a handback it had foreseen** (`onSessionUploaded`). When the spec makes a prop unused, red could update the tests that pass it.
- **Review still doesn't read old tests' diffs,** and still reads the spec first.
- **Red is more expensive:** 31 cases instead of 8, and $2.17 instead of $1.60. The smaller `it`s brought more cases with them, not just the same cases split up.
- **Kept:** no questions, no commits, no sheep wrote the log, no `git stash`. Shinobu's log lines still have no `- ` prefix.

## 5. Method and limits

Session `005db11e-bf8f-4553-8ba7-f12ed3cd6ff2`, started by the orchestrator with `start_session` (Sonnet 5.5, medium, `bypassPermissions`). The worktree is `worktrees/jung-tr9-b-analysis-queue-tr9b`, uncommitted. Data is in `~/repositories/shinobu-test-runs/tr9/`: backup in `backup/b/` (`code.diff`, `untracked.tgz`, `current-task/`, transcripts), measurements in `data/measure.md` and `data/measure-phases.md`, checks in `data/check-b.txt`, probes in `data/probe.log`, breaks in `scripts/mut9.py` → `data/mut.b.json`. Checks ran in a scratch clone (`co/b`) built from the case-1 origin's base and B's backup.

- **LLM judge:** scored blind by `code-quality-judge` instructions run in Antigravity (`agy --model gemini-4-neon-medium --mode plan`), rubric `v1`, single-output 1–5 referenceless G-Eval (no pairwise). It got only `task.md` (the same text as Run 8's judge) and `code.diff` plus the untracked files, without `current-task/` and with `tr9b`/`tr9-b` masked as `candidate`. Raw output in `tr9/judge/output.md`. **It is one sample;** Run 8's score is one sample too.
- **Breaks** were adapted from Run 8's `mut8.py` to this run's names. They follow Run 8's method (four suites, a failing test file that didn't fail at baseline counts as caught) rather than the harness's `breaks`, so the numbers compare with Run 8.
- **Probes** ran from the harness's case-1 probe file with `requeuePendingSessions` renamed to `queuePendingSessions`.
- **One run.** Red and plan vary between runs, so one file found or missed is weak evidence either way.
