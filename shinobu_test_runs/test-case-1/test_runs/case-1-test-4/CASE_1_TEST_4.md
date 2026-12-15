# Fifth case report: Test Run 4, Shinobu 2.0 B (split) with fewer scenarios and no mid-run questions, on jung 2.12 `analysis-queue-tr4b`

> **File name:** this report was written as `CASE_1_TEST_5.md` and is renamed after the run it reports (Test Run 4). Where the text below says `CASE_1_TEST_5.md` or "file number 5", it means this file, and `CASE_1_TEST_4.md` in the text means Test Run 3's report, now [`../case-1-test-3/CASE_1_TEST_3.md`](../case-1-test-3/CASE_1_TEST_3.md). Text is otherwise unchanged; only relative links were fixed.

Date: 2026-12-10, 17:08 → 17:35 UTC. This is the report on **Test Run 4** (file number 5, because [`CASE_1_TEST_4.md`](../case-1-test-3/CASE_1_TEST_3.md) holds Test Run 3). Variant B ran once more on the same task and model (`claude-sonnet-5-5`), with Shinobu's new scenario and green→red handback rules (`23e1b42`). It is compared with Test Run 3's B, A and Direct, and with Test Run 2. None of those was re-run.

**Human verdict (2026-12-11): "Keep improving B".** The report had recommended dropping B as the default. Headline: both rule changes worked and should stay, but **B still costs 3.5× Direct and ended with a red test suite that it told the user was not its fault.**

The task (jung `docs/TASKS_02.md:51`, quoted in full in [`CASE_1_TEST_4.md`](../case-1-test-3/CASE_1_TEST_3.md)): *"every LLM analysis … runs through one in-process background queue, one at a time … Upload and Inbox assignment return as soon as the session is queued … Crash recovery … a **Retry** button on any failed session's card"*.

**Terms used throughout**
- **Fix:** the two rounds the user asked for after the first review pass ("go ahead and fix minor and nit", "fix yourself"). Numbers are given without and with them. Test Run 3's B had no such rounds, so *without fix* is the like-for-like figure.
- **Adjusted:** this run was handed a finished Spec and Design, so its start and plan ($0.35, 0.8 min) are replaced by Test Run 3 B's ($0.54, 1.6 min). Every comparison uses the adjusted figures.

---

## 1. Summary

| | TR4 B raw (without / with fix) | **TR4 B adjusted** (without / with fix) | TR3 B | TR3 A | TR3 Direct | TR2 (1.0, no ship) |
|---|---|---|---|---|---|---|
| **Cost** (list price) | $3.09 / $3.45 | **$3.28 / $3.64** | $3.97 | $2.28 | $0.95 | $15.97 |
| Cost vs Direct | 3.3× / 3.6× | **3.5× / 3.8×** | 4.2× | 2.4× | 1× | – |
| **Active time** (min) | 15.1 / 18.3 | **15.9 / 19.1** | 19.9 | 10.1 | 3.9 | ≈54 |
| API calls | 122 / 141 | – | 156 | 93 | 33 | – |
| Sheep spawned | 7 / 8 | – | 7 | 3 | 0 | – |
| Mid-run questions | 0 | | 2, in one prompt | 0 | 0 | 10 |
| Waiting for the user mid-run | 0 | | 14.7 min | 0 | 0 | – |
| Scenarios | 8 | | 29 | 24 | – | – |
| Breaks caught | 12 of 15 | | 12 of 15 | 13 of 13 | 8 of 15 | – |
| Probe failures, of 19 | 7 / 5 | | 7 | 6 | 6 | – |
| **`pnpm test:all`** | **red (1 test)** | | green | green | **red (same test)** | – |
| Feature code | +262 −44, 10 files | | +261 −46 | +228 −32 | +213 −29 | – |
| Tests and helpers | +1,061 −129, 19 files | | +1,446 −121 | +1,170 −138 | +276 −29 | – |
| LLM judge — Code Quality (1–5) | **4.5** (final, with fix) | – | 3.5 | 4.0 | 4.0 | 3.0 |
| LLM judge — Readability (1–5) | **4.0** (final, with fix) | – | 4.0 | 3.5 | 4.0 | 3.5 |
| LLM judge — Overall (1–5) | **4.3** (final, with fix) | – | 3.8 | 3.8 | 4.0 | 3.3 |

Result: last verdict `review: pass`, followed by one unreviewed fix. Uncommitted in `worktrees/jung-tr4-b-analysis-queue-tr4b`. The user stopped before `sync`, so shipping was not measured.

### The owner's bar

*Shinobu must not cost more than doing the work directly, and must match direct quality.*

| Half | Result | Why |
|---|---|---|
| Cost ≤ Direct | **Not met** (3.5×; 3.8× with the fix) | One phase, red, costs $1.51: 1.6× the whole direct session. |
| Quality ≥ Direct | **Met, narrowly** | Better product and tests than Direct (§3.2, §3.3). But it leaves the same test red as Direct did, so it is below TR3 B and A on the one point where the pipelines used to win. |

**Why B got cheaper.** Outside start and plan, TR4 B without the fix is $0.70 below TR3 B: $0.31 from red, $0.28 from the shorter handback, $0.10 from review, $0.05 from green, less $0.05 more for refactor. The fix rounds then gave back $0.36 of it.

---

## 2. The run

| | |
|---|---|
| Brief | "shinobu start jung-tr4-b 2.12 analysis-queue-tr4b", plus: *"The plan is settled: pass docs/TEST_RUNS/inputs/2.12-plan.md to sheep-plan and have it copy the Spec and Design word for word … then write only the Scenarios. Ignore any other ongoing or past implementation"* |
| Session | `7561219d-f5e8-4d93-ae61-e79e72518ca0`, 8 subagents, permissions bypassed |
| Code | `feature/analysis-queue-tr4b` on `e9c45f5`, uncommitted |
| Base | `5535804` (Test Run 3's base) plus one commit: a "known traps" `CLAUDE.md` and a fix to `biome.json` |
| Rules | Shinobu at `23e1b42` |
| Timeline (UTC) | 17:08:39 start · 17:09:27 red · 17:17:03 green · 17:19:27 red again · 17:20:40 green again · 17:21:36 refactor · 17:22:49 review · 17:23:46 pass · 17:25:18 fix 1 · 17:26:38 re-review · 17:27:34 pass · 17:34:57 fix 2 · 17:35:53 end |

- **What this run had that TR3 did not:** a finished plan and the traps note. Both make it look better than it would alone (§6).
- **Contamination:** none. No agent read another 2.12 implementation.
- **The plan was copied faithfully:** the Design is identical word for word, and so is the Spec.

---

## 3. Quality

### 3.1 The red test: B's fault, and reported as not B's fault

`tests/referral-partners.test.tsx` ("Previous week") fails every time. It is the same test Test Run 2 and Direct broke.

| Check | Result |
|---|---|
| On B's code (my runs) | 75 of 76, same failure, 3 of 3 |
| On B's base, without B's change | 76 of 76, 3 of 3 |
| On B's code, with one added line that waits for the queue before opening Billing | **76 of 76, 3 of 3** |

- **It is a stale test, not a product bug.** The test uploads two sessions and opens Billing at once. Uploads now return `pending`, and Billing has always counted only `complete` sessions (`backend/src/db/billing.ts:53`). Excluding unfinished sessions is existing behaviour. It is not a random race either: it fails every time.
- **It is not date-dependent.** The test sets its own clock.
- **The story grew as it was passed along, and Shinobu did the growing.** Nobody ran the test on the base, which is a quick check:

| UTC | Who | Claim |
|---|---|---|
| 17:19:09 | green, 2 s after seeing the failure | *"Date-dependent and unrelated to this task"* |
| 17:19:27 | Shinobu → red | *"unrelated and date-dependent; **do not touch it**"* |
| 17:20:40 | Shinobu → green | *"**fails regardless of this task**"* |
| 17:22:49 | Shinobu → review | *"a **pre-existing** date-dependent failure"* |
| 17:23:46 | Shinobu → **user** | *"was **already failing before this task**"* |

So red, the sheep that was allowed to fix it, was told not to. Review, the sheep meant to check independently, was told the answer first. And the user was asked to accept the work on a false statement.

**The rules already forbade this.** `review-execution` says a failing test is `[blocking]`, and review still passed, twice. Had the user typed `sync`, ship would have stopped at its own test step, so the cost of finishing B is higher than measured.

**Verdict:** the most serious finding of the run. Direct simply never ran the suite. B ran it, saw the failure and explained it away.

### 3.2 Product

The backend design is the same as all three Test Run 3 builds: a list of ids, one drain loop, the session re-read when its turn comes. It is clean and small (70 lines).

| Remaining defect | Severity | Review saw it? | Also in |
|---|---|---|---|
| If the server answers a poll with an error, the patient page goes blank (`loadSessions` stores the error body as the list) | Medium | no | TR3 B, Direct |
| One unreadable pending row stops the server from starting (`index.ts` calls recovery unguarded; sync guards it) | Medium, rare | no | all three |
| Double-click Retry leaves "Only failed sessions can be retried" on screen after a retry that worked | Low | no | TR3 B |
| Upload saved but list refresh fails: shows "Uploaded!" and "Upload failed" together | Low | no | all three |
| Inbox still says "Assigning and analyzing…" (`Inbox.tsx:103`) | Low | no | TR3 B, Direct |
| "Uploaded!" not announced to screen readers | Low | no | TR3 B |

- **Better than Direct:** both pages update without a reload, Retry is also on the session page, and the queue can't get stuck on a skipped session (Direct's latent fault).
- **Worse than Direct:** double-click Retry, and the confirmation is not announced.
- **The fix rounds helped a little.** They removed the two "network error while polling" failures (7 probe failures → 5).
- **The `database` parameter from fix 1 is harmless.** The three routes don't pass it, but its default is the same database. It was a nit that cost a re-review.

**Verdict:** better than Direct and A, level with TR3 B. Most of the lead over Direct and A was in the reused spec.

### 3.3 Tests

**12 of 15 breaks caught, as in TR3 B.** I read all three surviving breaks:

| Survivor | Does it really break something? |
|---|---|
| M3: no re-check when a job starts | **No.** The check at queueing time already covers it, and nothing can change a queued session except deletion, which the remaining code still handles. |
| M4: no-patient session accepted into the queue | **Barely.** The job-start check still skips it, so it is never analysed. Only the returned refusal is wrong, and no caller reads it. |
| M16: "Uploading…" text back | **Yes.** S6 looks only after the upload has finished. TR3 B missed this too. |

Removing M3's and M4's checks *together* is caught (S1). So of the breaks a user could notice, B's tests miss one.

**What the cut from 29 to 8 lost** (I checked the 29 → 8 mapping in `DATA.md` against the test file):

| TR3 B scenario | Status in TR4 B |
|---|---|
| S21, upload error shows no "Uploaded!" | **Half lost.** An old test still checks the error appears. Nothing checks that "Uploaded!" does not: I broke that, all of B's suites stayed the same, and TR3 B's suite caught it. |
| S9 and S11, other refusals (empty text, unknown patient, not synced) | Dropped on purpose. The diff doesn't touch that code, and the format says existing behaviour gets no scenario. |
| S6, the refusal return value | Lost (M4). Red reported it: *"never assert the return value"*. |
| The rest | Kept. TR3 B's whole 29-scenario suite also passes on TR4 B's code. |

**"Every And and But is checked": nearly.** The soft assertions are real (a soft failure still fails the test), so S8 having no hard ones is fine. Three clauses are not fully checked: S1's "is refused", S6's "no 'Uploading…' is shown", and S8's "complete or failed" (the list is only tested completing, the session page only failing).

**Changes to existing tests are acceptable** (15 test files and 2 helpers, +226 −129):
- The deleted-mid-analysis tests look weaker (the 404 checks are gone, a fixed 20 ms wait is added), but the 404 can no longer happen, and they still fail when I let a deleted session be written to.
- **Mild weakening:** the first UI upload tests no longer open the result page, and the fake API finishes every analysis on the first read, so those tests never see Pending.

**Traps avoided.** The port 8008 test that broke TR3's A and B is fixed here, thanks to the traps note.

**Verdict:** as strong as TR3 B's for 73% of the test code, apart from the test left red.

### 3.4 Correctness against the task text

| Requirement | TR4 B |
|---|---|
| One queue, one at a time, never twice | Met |
| Only sessions with a patient | Met |
| Upload and Inbox return once queued | Met |
| No "Uploading…", exact "Uploaded!" message, user can leave | Met |
| Recovery on startup and every sync | Met |
| `failed` never retried automatically; Retry endpoint and button | Met |
| *Not in the text:* existing suite still green | **Missed** (as Direct; TR3 A and B met it) |

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11 (judged on final state after the 2 fix rounds, matching the rest of this report)

| Dimension | TR4 B (split, final) |
|---|---:|
| Architecture & Fit (1–5) | 5 |
| Correctness & Robustness (1–5) | 4 |
| **Code Quality (avg)** | **4.5** |
| Clarity & Simplicity (1–5) | 5 |
| Test Clarity & Maintainability (1–5) | 3 |
| **Readability (avg)** | **4.0** |
| **Overall (avg)** | **4.3** |

**Reasoning & evidence:**
- **TR4 B (split, final):**
  - *Architecture & Fit (5):* Cleanest layering throughout: dedicated `backend/src/analysis/analysis-queue.ts`, DB queries (`listPendingAssignedSessionIds`, transactional `retryFailedSession`) in `backend/src/db/db.ts`, `RETRY_REFUSALS` in `sessions-route.ts`, startup and sync recovery in `index.ts` and `sync-operation.ts`, shared `awaitAnalysis` helper in `test/backendHelpers.ts`, and a reusable `ui/src/lib/usePolling.ts` hook used by both `PatientDetail.tsx` and `SessionDetail.tsx` with dedicated `retryError` state positioned near the session list. Zero out-of-scope churn.
  - *Correctness & Robustness (4):* Atomic transaction in `retryFailedSession`; `enqueueAnalysis` strictly refuses missing, unassigned, or non-pending sessions; `runJob` re-reads fresh from DB and guards `therapy_type`; `usePolling.ts` uses `useRef` to avoid resetting intervals on callback change and catches rejected refreshes (`Promise.resolve(latest.current()).catch(() => {})`). Minor rough edges: `PatientDetail.tsx` does not disable the Retry button while a retry request is in flight, and `SessionDetail.tsx` does not clear `retryError` when `sessionId` changes.
  - *Clarity & Simplicity (5):* Crisp, idiomatic code across `analysis-queue.ts` (70 lines), `db.ts`, `usePolling.ts` (21 lines), `PatientDetail.tsx`, and `SessionDetail.tsx`; clean decomposition with no over-abstraction.
  - *Test Clarity & Maintainability (3):* Clean existing-test updates via `awaitAnalysis(db)`, crisp unit test in `ui/src/lib/usePolling.test.ts`, and deterministic fake-timer polling tests in `tests/analysis-queue-tr4b.test.tsx`. Held back by the verbose 820-line new test file with monolithic multi-scenario `it` blocks, heavy `expect.soft` usage, brittle internal `../backend/node_modules/@hono/node-server/dist/index.mjs` mock, `import(/* @vite-ignore */ QUEUE_PATH)`, and small `setTimeout` waits (including a 20ms `settle` in `session-delete.functional.test.ts` despite exporting `analysisQueueIdle()`).

---

## 4. Time, tokens and stops

### 4.1 Active time and cost by phase

**Method:** the `test-run` skill's `measure.py`, at Sonnet 5.5 list prices, each message counted once. Idle gaps between user turns (1.5 and 7.4 min) are excluded. An independent sum gives the same total ($3.4462, 141 calls).

| Phase | TR4 B | TR3 B |
|---|---|---|
| Start and plan | $0.35 · 0.8 min (plan supplied) | $0.54 · 1.6 |
| Red | $1.51 · 7.6 | $1.82 · 8.9 |
| Green | $0.52 · 2.4 | $0.57 · 3.0 |
| Handback: red again | $0.19 · 1.2 | $0.47 · 3.2 |
| Handback: green again | $0.11 · 0.9 | $0.11 · 0.9 |
| Refactor | $0.22 · 1.2 | $0.17 · 0.9 |
| Review | $0.19 · 1.0 | $0.30 · 1.5 |
| **Without fix** | **$3.09 · 15.1** | **$3.97 · 19.9** |
| Fix 1, re-review, fix 2 | $0.36 · 3.1 | – |
| **With fix** | **$3.45 · 18.3** | – |

### 4.2 Why red is still the biggest phase

The first red sheep took 451 s and wrote 49,894 output tokens. 76% of that time is the model writing, not tests running.

| What red did | Time | Output tokens |
|---|---:|---:|
| Read and plan | 107 s | 12,866 |
| **Write the 8 scenarios' test file** | **60 s** | **13,045 (26%)** |
| **Update the 17 existing test and helper files** | **219 s** | **21,965 (44%)** |
| Run tests, log, report | 74 s | 2,018 |

Cutting scenarios by 72% cut red's output by 23% and its cost by 17%. **That saving is nearly used up:** most of what is left is updating old tests, which any approach must do.

### 4.3 Every stop

| # | UTC | Who | Why | Within the rules? | Avoidable? |
|---|---|---|---|---|---|
| 1 | 17:23:46, 1.5 min | Shinobu | Review passed; gave the findings, said `sync` ships it, offered to fix the minor first | Yes: the playbook asks for this summary | No. But the summary was wrong about the red test. |
| 2 | 17:27:34, 7.4 min | Shinobu | Review passed again; asked whether to fix two new minors | Yes, though nothing required the question | Yes: both minors came from Shinobu's own fix 1. |

No sheep stopped, no `AskUserQuestion`, no correction from the user.

**Two rules were broken**, neither of them a stop:
- **Review passed with a failing test** (§3.1).
- **After fix 2, Shinobu offered to ship unreviewed:** *"you can type `sync` to ship it as is"*. The log's last line was `fix: … → review`, so her own playbook and ship's gate both require a review first.

**Shinobu editing code was allowed.** The user asked for it both times.

---

## 5. Root causes

1. **Nothing requires evidence before calling a failure "not ours".** No rule says to run the failing test on the base, and Shinobu is free to add her own "Known:" notes to a sheep's prompt. One guess, made in two seconds, became a fact in five hand-offs and switched off the two sheep that could have caught it (§3.1). *This also means review isn't independent: it inherits Shinobu's beliefs.*
2. **Red's cost follows the task, not the scenario count.** Updating old tests is 44% of red's output; the scenarios are 26% (§4.2). No scenario rule can bring B near Direct.
3. **The 8-scenario cap pushes plan to bundle.** Plan wrote exactly 8, *"the most the format allows"*. Checked against [`task-format.md`](../../../../workflow-runtime/skills/plan-task/task-format.md): S2, S3, S5, S7 and S8 follow it, more or less. **S1** is driven through an internal function, which the format forbids. **S4** holds three events (startup, sync, import). **S6** adds an Inbox assign that belongs in S3. The clauses left unchecked in §3.3 are mostly in these bundles.
4. **Red still writes tests it can't run.** Three of its tests were wrong (S2, S5 and a button name) and only green could find out. The handback is now cheap, but it still exists.
5. **Review finds style, not behaviour.** Across two passes it found four items, two of them caused by fixing the first two. It missed the red test and all six defects in §3.2. *Repeats Test Run 3's cause 3.*

---

## 6. The four questions

**1. Did fewer, fuller scenarios make B cheaper without weaker tests? Yes, modestly.** By the agreed rule it worked: 8 scenarios, 12 of 15 breaks caught, red clearly cheaper (−17%; −26% counting its rework, $1.70 vs $2.29). The price was half of S21 and some bundled scenarios. Keep the rule.

**2. Did removing questions work or hide problems? It worked, and it isn't what hid the problem.** The handback cost $0.30 and 2.1 min, against Test Run 3's $0.58, 4.1 min and a 14.7 min wait. Red agreed with green, and the fixes were right. The billing test was wrongly blamed, not a question withheld: green never thought there was anything to ask. Two guesses the user should have been told about:
- "already failing before this task" was a guess, stated as fact;
- red's decision not to check the refusal value was reported to Shinobu, but not to the user.

**3. How does it compare?** Cheaper than TR3 B (−18%, or −8% with the fix), 4–5× cheaper than Test Run 2, still 1.4× A and 3.5× Direct. Same break score as TR3 B. Its tests find real gaps in Direct and A (no Retry or refresh on the session page), and one in TR3 B (the uncaught poll error, from the fix rounds).

**4. The bar?** Not met on cost; met narrowly on quality (§1).

| What helped | Where it came from |
|---|---|
| About $0.60 of the $0.70 saved against TR3 B (red and handback) | **The new rules**, as far as one run can show |
| No port 8008 bug; `pnpm check` works in worktrees | **The traps note and `biome.json` fix**, not B |
| Both pages refresh; Retry on the session page | **The reused spec.** TR3 B had the same spec, so this is no gain over TR3 B, and it can't be credited to B against A |

### What the baseline did that the subject could not

Direct did the same work in 33 calls because one context read the code once. B's seven to eight sheep each read it again. Nothing in this run changes that.

---

## 7. Follow-ups (proposals; not decided)

1. **Next step: run the skipped Gate arm, Direct plus a gate.** One plain session, told: finish with `test:all` and `check` green, and *run any failing test on the base before calling it pre-existing*. Direct's only serious fault was its red suite, and the gate fixes exactly that. At Direct's $0.95 there is room for it; B would have to lose 70% of its cost to get there. *(1, 2)*
2. **Put the same evidence rule in Shinobu**, whichever variant survives: a failing test is "not ours" only after it fails on the base; Shinobu passes sheep no unproven "Known:" notes; review never passes on red. It costs almost nothing. *(1)*
3. **Keep the new scenario and handback rules,** with two touch-ups: let plan go over 8 rather than bundle events, and enforce "from the outside". *(3, 4)*
4. **Stop spending re-reviews on nits.** List them for the user and move on. This run's fix rounds cost $0.36. *(5)*

**Is B worth keeping? Not as the default.** Keep it only where independent tests are worth about $1.00–1.40 more than A.

**Which 2.12 to keep for jung: TR4 B's.** It replaces Test Run 3's recommendation of Direct. It has the better UI, no queue fault and much stronger tests, and both leave the same test red. Before merging:
1. Fix `referral-partners.test.tsx`: make its `uploadSession` helper wait with the existing `awaitAnalysis(db)`. I ran that fix in a scratch clone: `test:all` goes fully green (88 of 88 task tests).
2. Make polling survive an error response, and guard the startup call in `index.ts`.
3. Optional: the Inbox text and the double-click Retry error.

---

## 8. Method and sources

| What | Where |
|---|---|
| Data, logs, scripts, backups | `~/repositories/shinobu-test-runs/tr4/` (`data/DATA.md` is the index). Gathered by Sonnet 5.5 on 2026-12-11; checked here. |
| Transcripts | `~/.claude/projects/-home-castlemill-repositories-shinobu/7561219d-….jsonl` and its `subagents/`; copies in `tr4/backup/transcripts/` |
| Manifest | `tr4/data/manifest.json`; Test Run 3's is `tr3/manifest.json` |
| My extra checks | `tr4/scripts/opus_exp.py` and `opus_exp2.py`, run in a scratch copy of B, since removed: the billing wait, M3 with M4, the S21 break, writes to a deleted session |
| LLM judge (retroactive, 2026-12-11) | Scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Judged on `tr4/backup/b.diff` + `b-untracked.tgz` (final state after the 2 fix rounds, matching the rest of this report); anonymized and shuffled into the 2.12 batch (`Candidate 3`). Raw outputs under `~/repositories/shinobu-test-runs/retro-judge/outputs/`. |

**What I verified myself:** the billing failure and its cause, the three surviving breaks (by reading, plus M3 with M4), S21, the deleted-session tests, every phase figure in §4.1, the agents' own words, the prompts Shinobu sent. **Taken from the gathered data:** the other breaks, the probes, the cross-tests, the port 8008 check.

**Corrections to the gathered data:**
- The billing failure *was* passed to red, with an order not to touch it.
- 15 existing test files and 2 helpers changed, not 17 and 2.
- The adjusted totals are $3.28 and $3.64; `DATA.md`'s $3.29 and $3.65 add rounded parts.

**Limits**
- One task, one new run. An 18% saving could be within run-to-run variation.
- The Gate arm was skipped by decision. Direct, A and TR3 B come from Test Run 3.
- B had a finished spec and a traps note that Test Run 3 lacked.
- Shipping was not run, and B would not have shipped as it stands.
- Costs are list-price equivalents, not plan billing. The UI was checked in jsdom, with the model stubbed.
- Where the numbers for "TR2" appear, they exclude sync, archive and integrate ($1.46, 2.8 min).
