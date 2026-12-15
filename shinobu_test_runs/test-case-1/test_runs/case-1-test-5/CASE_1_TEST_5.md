# Test Run 5 report: Shinobu A (merged) and B (split) on jung 2.12 `analysis-queue`

Date: 2026-12-11, 13:14 → 13:53 UTC. The same task, plan and base commit, built once with A and once with B by Sonnet 5.5 sessions, to try the new uncommitted rules. Baselines are Test Run 4 B (up to its first pass) and Test Run 3 A.

**Human verdict (2026-12-11):** *"Still not a decision to be made now"* on A or B. *"Green should always been given the specs as context"*; red is to be changed. Headline: **B got slower and dearer than in Test Run 4; A is far cheaper for about the same quality, partly because its build sheep skipped its own rules.**

The task: plan in `~/repositories/shinobu-test-runs/tr5/2.12-plan.md` (requirements R1–R11), copied word for word into both `spec.md` files (checked).

---

## 1. Summary

| | A | TR3 A | B | TR4 B |
|---|---:|---:|---:|---:|
| **Cost, without start and plan** | **$1.44** | $1.79 | **$3.30** | $2.74 |
| **Active time, without start and plan** (min) | **9.1** | 8.6 | **25.7** | 14.3 |
| Cost / time, whole run | $1.85 / 9.9 | $2.28 / 10.1 | $3.56 / 26.5 | $3.09 / 15.1 |
| API calls / transcripts | 68 / 4 | 93 / 4 | 151 / 12 | 122 / 8 |
| Sheep spawned | 3 | 3 | 11 | 7 |
| Review rounds to pass | 1 | 1 | 2 | 1 |
| Stops / questions mid-run | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 |
| **Breaks caught** | **13 of 15** | 13 of 13 | **12 of 15** | 12 of 15 |
| Probe failures, of 19 | 5 | 6 | 6 | 7 |
| **`pnpm test:all`** | **green** | green | **green** | red (1) |
| `check` / `typecheck` | clean, 1 old warning / clean | clean | clean, 1 old warning / clean | clean |
| Requirements R1–R11 met | 11 | – | 11 | – |
| Feature code | +294 −39, 10 files | +228 −32 | +204 −38, 9 files | +262 −44 |
| Tests and helpers | +838 −101, 17 files | +1,170 −138 | +1,016 −118, 18 files | +1,061 −129 |
| Task test file: lines, run time | 645, **1.4 s** | – | 752, **24.6 s** | 820, – |
| LLM judge — Code Quality (1–5) | **4.0** | 4.0 | **4.0** | 4.5 (after fix) |
| LLM judge — Readability (1–5) | **4.5** | 3.5 | 3.0 | 4.0 (after fix) |
| LLM judge — Overall (1–5) | **4.3** | 3.8 | 3.5 | 4.3 (after fix) |

Where B is better: its review found a real bug and had it fixed; its session page survives a failed refresh (A's goes blank); its test titles read as Gherkin; its queue module is shorter (74 lines against 109).

## 2. The runs

| | A | B |
|---|---|---|
| Session | `63f349d1-3fe4-4f7b-89f3-9219b98d57aa` | `3d0e4777-36cc-4d24-bae6-5cb9099cbffc` |
| Code, uncommitted on `e9c45f5` | `worktrees/jung-tr5-a-analysis-queue-tr5a` | `worktrees/jung-tr5-b-analysis-queue-tr5b` |
| Timeline (UTC) | 13:14:05 start · 13:14:59 build · 13:22:23 review · 13:23:48 pass | 13:26:55 start · 13:27:47 red · 13:36:33 green · 13:40:06 red again · 13:42:32 green · 13:43:34 refactor · 13:45:20 review: changes · 13:47:09 red · 13:48:46 green · 13:50:09 refactor · 13:51:47 review · 13:53:13 pass |

- Rules: `ef8bda5` plus the uncommitted `workflow-runtime/` changes, saved in `tr5/rules.txt` and unchanged through both runs.
- **The app changed the first message.** Both prompts were wrapped in "Background … Task: …" and a pointer to a shared notes folder. B's also began with a notice naming session A. Both Shinobus listed the notes folder; it held nothing.
- **B needed the user's go-ahead.** The app refuses a start on an automated turn, so the user typed "Start B". No run time is affected.
- **Contamination:** none. No agent read another 2.12 build. A's Shinobu read 30 lines of `tr5/rules.txt` (the rules diff).

## 3. Quality

### 3.1 Product

Both use the same design and meet R1–R11. Of Test Run 4's six leftover defects:

| Defect | A | B | Seen by review? |
|---|---|---|---|
| A refresh answered with an error blanks the patient page | present | present | no |
| One unreadable pending row | server starts, but that row and all later ones are never recovered, silently | **server crashes at startup** | no (B's flagged the same gap in sync, not at startup) |
| Double-click Retry shows an error after a retry that worked | present | present | no |
| Upload saved, list refresh fails: "Uploaded!" and "Upload failed" | present | present | no |
| Inbox still says "Assigning and analyzing…" | present | present | no (A's build sheep mentioned leaving it) |
| "Uploaded!" not announced to screen readers | present | present | no |

New: **A's session page goes blank and stops refreshing for good after one error reply** (checked: 0 further polls in 30 s; B made 10). B's patient page still has an unhandled error on a lost connection, which review passed as an unconfirmed nit.

**Verdict:** level. Each has one worse fault than the other.

### 3.2 Tests

| Break that survived | A | B | Could a user notice? |
|---|---|---|---|
| M3: no re-check when a job starts | caught | survived | No: the check at queueing covers it |
| M4: no-patient session accepted | survived | survived | No: such sessions are never `pending`, so the status check refuses them |
| M16: "Uploading…" text back | survived | survived | **Yes**: both look only after the upload ends |

So each misses exactly one break a user could notice. B's tests wait in real time (four waits of 3 s or more), so its file takes 24.6 s against A's 1.4 s, and every sheep that ran the suite paid for it.

### 3.3 Maintainability

- **A:** a shared `usePolling` hook. Leaves dead code: `setAnalyzerForTests` in the product, `failRetry` in `test/fakeApi.ts`.
- **B:** a smaller queue, but the polling code is written twice, and with no "queue is idle" hook (Design asked for one; green never sees Design) its tests sleep instead.

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11

| Dimension | A (merged) | B (split) |
|---|---:|---:|
| Architecture & Fit (1–5) | 4 | 4 |
| Correctness & Robustness (1–5) | 4 | 4 |
| **Code Quality (avg)** | **4.0** | **4.0** |
| Clarity & Simplicity (1–5) | 5 | 4 |
| Test Clarity & Maintainability (1–5) | 4 | 2 |
| **Readability (avg)** | **4.5** | **3.0** |
| **Overall (avg)** | **4.3** | **3.5** |

**Reasoning & evidence:**
- **A (merged):**
  - *Architecture & Fit (4):* Clean, idiomatic placement throughout: `backend/src/analysis/analysis-queue.ts` encapsulates the single FIFO queue and lazy drain loop; `backend/src/db/db.ts` adds `listPendingAssignedSessionIds` and transactional `retryFailedSession` (`RetryRefusal`/`RetryResult`) matching the existing `assignSessionToPatient` pattern; `backend/src/routes/sessions-route.ts` adds `POST /api/sessions/:id/retry` and updates upload/assign to enqueue and return pending immediately; `backend/src/index.ts` and `backend/src/sync/sync-operation.ts` wire crash recovery cleanly; `ui/src/lib/usePolling.ts` shares polling cleanly between `PatientDetail.tsx` and `SessionDetail.tsx`, and `"Uploading…"` and `onSessionUploaded` are cleanly removed. Minor blemishes: `setAnalyzerForTests` in `analysis-queue.ts` and `failRetry` in `test/fakeApi.ts` are unused dead test hooks.
  - *Correctness & Robustness (4):* `enqueueAnalysis` validates `!session || deleted_at !== null || patient_id === null || status !== "pending"`, deduplicates via `active` Set, and `runJob` re-reads fresh from DB (also checking `therapy_type === null`). `drain` removes from `active` in `finally`, `ensureDraining` re-checks `waiting.length > 0` in `.finally()`, and `requeuePendingSessions` catches errors so startup/sync never fail. `PatientDetail.tsx` and `SessionDetail.tsx` guard polling promises with `.catch(() => {})`. Minor rough edges: no double-click guard on the `Retry` button (a rapid second click would hit 409 and flash an alert), and `enqueueAnalysis(id, otherDb)` would use the active drain's `database` if already draining.
  - *Clarity & Simplicity (5):* Concise, high signal-to-noise implementation (`analysis-queue.ts` 109 lines, `usePolling.ts` 14 lines, `db.ts` 40 lines) with consistent, self-explanatory naming and straightforward control flow.
  - *Test Clarity & Maintainability (4):* `tests/analysis-queue-tr5a.test.tsx` (645 lines) is well-structured into focused `describe`/`it` blocks (`S1`–`S8`) using deterministic holds (`probe.holds` + `waitStarted` + `waitForAnalysisIdle`) and fake timers for polling. Minor blemishes: one 30ms `setTimeout` in `S4` (`starts no recovery when the app is imported`) and `ui/src/pages/__tests__/PatientDetail.functional.test.tsx` hardcodes `sessionId={1}` instead of capturing the created ID. Existing test updates preserve behavioral assertions cleanly.
- **B (split):**
  - *Architecture & Fit (4):* Places the queue cleanly in `backend/src/analysis/analysis-queue.ts`, wires startup recovery in `backend/src/index.ts` and sync recovery in `backend/src/sync/sync-operation.ts`, and adds `POST /api/sessions/:id/retry` in `backend/src/routes/sessions-route.ts` matching `ASSIGN_REFUSALS`. Minor blemishes: `requeuePendingSessions` embeds a raw SQL query directly in `analysis-queue.ts` instead of `backend/src/db/db.ts`; `ui/src/pages/PatientDetail.tsx` and `ui/src/pages/SessionDetail.tsx` duplicate the 3s polling `useEffect`; `PatientDetail.tsx` reuses the upload card's `error` state for `handleRetry` failures.
  - *Correctness & Robustness (4):* Good guards in `analysis-queue.ts` (tracks `known` per `DB` instance in a `Map<DB, Set<number>>`, fails a pending row with null `therapy_type` via `failSession` instead of leaving it stuck, wraps recovery in `try/catch` in `sync-operation.ts`). Minor rough edges: `retryFailedSession` in `db.ts` is not wrapped in a transaction (a concurrent delete between `getSessionRow` and `UPDATE` yields `not_failed` instead of `session_not_found`, and `getSessionRow(database, id)!` assumes the row still exists); `PatientDetail.tsx` does not disable the Retry button while in flight and passes `loadSessions` directly to `setInterval` without catching rejections.
  - *Clarity & Simplicity (4):* `analysis-queue.ts` (74 lines), `sessions-route.ts`, `db.ts`, and the UI page edits are concise and straightforward to read.
  - *Test Clarity & Maintainability (2):* `tests/analysis-queue-tr5b.test.tsx` (752 lines) relies on real 3.6-second sleeps (`await sleep(3600)` in 4 places with 15s–30s timeouts) instead of fake timers, plus `await sleep(30)` twice in `afterEach`, mocks an internal `../backend/node_modules/@hono/node-server/dist/index.mjs` path, and packs many assertions into monolithic `it` blocks. Also adds a `settle` 50ms sleep in `session-delete.functional.test.ts` and duplicates an `expect(vi.mocked(analyzeTranscript).mock.calls)` assertion right after `vi.waitFor` in `inbox-route.functional.test.ts`.

## 4. Time and cost

No stops, no questions and no user messages in either run, so active time is start to finish.

| Phase | A | B | TR4 B |
|---|---:|---:|---:|
| Start and plan | $0.41 · 0.8 | $0.26 · 0.8 | $0.35 · 0.8 |
| Build (A), first red (B) | $1.17 · 7.4 | $1.32 · 8.8 | $1.51 · 7.6 |
| Green | – | $0.45 · 3.5 | $0.52 · 2.4 |
| Handback: red, green | – | $0.37 · 3.6 | $0.30 · 2.1 |
| Refactor | – | $0.19 · 1.8 | $0.22 · 1.2 |
| Review | $0.27 · 1.7 | $0.19 · 1.7 | $0.19 · 1.0 |
| **Review's rework:** red, green, refactor, review | – | **$0.79 · 6.4** | – |

The handback and the rework together are **$1.16 and 10 minutes, over a third of B**. Up to its first review verdict B cost $2.52 and 19.3 min: 8% cheaper than Test Run 4, but 35% slower.

## 5. The seven questions

**1. Is B cheaper and faster than in Test Run 4? No.** 20% dearer and 80% slower. Test Run 4's review passed a red suite, so some of its saving wasn't real.

**2. Is red leaner without getting weaker? Not clearly.** 42,942 output tokens, $1.28 and 644 lines as first written: 14–21% less. But it took 520 s against 451 s. It is no weaker: 12 of 15. The 8 main titles are readable Gherkin; the other 9 are not.

**3. Can green work without the spec? Yes by the rule, but it costs a round.** R1–R11 are met and green never read `spec.md`. Red tested the failed-retry alert (R9) only on the patient list, so green left it off the session page. That gap cost $0.79 and 6.4 min. The earlier handback (six old tests) was red missing them, not green lacking the spec.

**4. Is review better? In B yes, in A no.** B's first review found the R9 gap, quoting the clause and the code, plus four smaller points, two of them real bugs (sync recovery unguarded, an unhandled polling error). A's found only test-naming and coverage points, and missed the blanking session page. Neither passed a failing test, and neither saw any of the six old defects.

**5. Does the log work? Yes, with one slip.** No sheep wrote it, and every line matches. But Shinobu dropped the leading `- ` from every step line in both runs, which broke `wait.sh`.

**6. Is refactor worth keeping? Barely.** $0.35 and 3.4 min for one simplified lookup and one simpler "already queued" set. It left the duplicate polling and the sleeping tests.

**7. A or B? A, on this run:** 2.3× cheaper, 2.8× faster, and level on tests and defects. **But the gap is overstated:** A's build sheep skipped test-first and refactor (§6), so A did not run as designed.

## 6. Rules broken, ignored or unclear

1. **A's build sheep never opened the red, green or refactor skills,** which `build-task` tells it to follow. It wrote the code first and the tests last, never saw one fail, and said *"I did not run the separate refactor pass."* Nothing noticed. Shinobu told the user merged mode has no refactor step.
2. **All three reviews read the whole of `spec.md` first,** Design included. The rule is code first, never Design. A's then claimed not to have read Design before judging the code.
3. **Red missed six old tests** it must search for, and wrote 13 cases for 8 scenarios instead of one each.
4. **A's titles are not Gherkin.** Review saw it and called it minor.
5. **At most 2 of the 11 build and review sheep read jung's `CLAUDE.md`** (the traps note), which their rules say to read first.
6. **Plan wrote 8 scenarios again,** the maximum. S1 is still driven through an internal function, which the format forbids.
7. **Unclear:** whether `Result:` lines keep their `- ` in the log; and whether Shinobu may tell red how to fix a handback, as she did.

Kept: no questions, no commits, nobody called a failure unrelated.

## 7. Follow-ups (proposals; not decided)

1. **Make red prove it is complete before green starts:** its reply lists every requirement clause and edge-case row with the test that checks it, on every page it applies to, plus every old test that uses a changed request. This targets the $1.16 and 10 min above.
2. Forbid real-time waits in tests.
3. Tell review to read `spec.md` only with the packed command, and put the skills `build-task` depends on in its prompt. Both were ignored as plain links.

## 8. Method and limits

- Data, logs, scripts and backups: `~/repositories/shinobu-test-runs/tr5/` (`data/manifest.json`, `data/measure.md`, `data/timeline.txt`, `data/mut.*.out`, `data/probe.*.log`, `scripts/mut5.py`, `backup/`).
- `measure.py` gives no active time for B, because the app's notice hid its first user message. I used start to finish, as there were no waits.
- `wait.sh` couldn't read these logs, so I used a fixed copy, `wait2.sh`.
- `test:all` ran twice in each scratch clone: the first run hit the known SQLite error, the second was green. All 15 breaks matched in both; the breaks use the same four test commands as Test Run 4. Probes and breaks ran at the same time, so ignore probe timings.
- **LLM judge (retroactive, 2026-12-11):** scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Diffs from `tr5/backup/{a,b}/code.diff` + `untracked.tgz` (excluding `current-task/`) were anonymized and shuffled into the 2.12 batch (`Candidate 5` = A, `Candidate 1` = B); raw outputs under `~/repositories/shinobu-test-runs/retro-judge/outputs/`.

**Limits:** one run per variant. A's baseline is older, had no supplied plan or traps note, and its tests were larger. The app started these sessions and added text to the prompt, unlike earlier runs. Costs are list-price equivalents. The UI was checked in jsdom with the model stubbed. Shipping was not run.
