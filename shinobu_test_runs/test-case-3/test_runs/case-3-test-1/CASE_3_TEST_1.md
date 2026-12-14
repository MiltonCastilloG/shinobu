# Case 3 Test 1 (`c3t1`): Shinobu A (merged) vs B (split) on jung 1.9 + 1.10 `three-scope-chat`

Date: 2026-12-14 (runs 17:13–17:38 UTC). Two Shinobu arms ran one after the other on test case 3 with the rules at `8bb852e` (clean `workflow-runtime/`, recorded in `~/repositories/shinobu-test-runs/c3t1/rules.txt`): **A** = one `sheep-build` (`merged`), **B** = separate `sheep-red`, `sheep-green`, `sheep-refactor` (`split`). Both on `claude-sonnet-5-5`, medium effort, bypass permissions. No Direct arm ran: the comparison points are the Antigravity Direct baseline `f3c51a3` (Gemini 4 Neon, interactive, not a cost peer) and the Reference `797e9d7` (twice revised post-hoc, baseline only).

**Human verdict:** Baseline for future test-case-3 runs (enough data to compare; merged arm A is being retired in the next breaking change, as it was never the goal). Both arms passed review on the first try, without a handback or a question. A cost $1.81 in 8.1 min and B cost $2.99 in 16.0 min. A did better on probes (25 vs 23 of 26) and on the checklist, but its build sheep skipped test-first and reported a refactor pass it never ran; the blind Neon judge scored B higher (4.0 vs 3.5).

The task: `~/repositories/shinobu-test-runs/c3t1/1.9-1.10-spec.md` (identical to the text between the markers in `../../brief.md`), handed to `sheep-plan` as settled and copied verbatim into both `spec.md` files (checked).

---

## 1. Summary

| | A (merged) | B (split) | Direct `f3c51a3` (baseline) | Reference `797e9d7` |
|---|---|---|---|---|
| Result | uncommitted in `worktrees/jung-c3t1-a-three-scope-chat-c3t1a`, review: pass | uncommitted in `worktrees/jung-c3t1-b-three-scope-chat-c3t1b`, review: pass | pushed | pushed |
| Active time | 8.1 min | 16.0 min ¹ | 20.1 min (task only) | – |
| Cost (list price) | $1.81 | $2.99 (1.65× A) | n/a (Gemini) | – |
| API calls · transcripts | 57 · 4 | 97 · 6 | 120 (95 + 25) | – |
| Prompt tokens (uncached + cache read + cache write) · output | 4.52 M · 60,033 | 8.49 M · 104,181 | 16.31 M · 104,307 | – |
| Questions · stops · user messages | 0 · 0 · 1 | 0 · 0 · 1 | 13 turns, 2 approval stops | – |
| Review rounds · handbacks | 1 · 0 | 1 · 0 | (own review subagent) | – |
| Scenarios · task test cases | 8 · 8 | 8 · 8 | – | – |
| Feature code (no `docs/`) | +1,281 −643, 18 files (**+664 −26 ignoring whitespace**) ² | +627 −31, 17 files (+604 −8 ignoring whitespace) | +1,349 −44, 20 files | +1,354 −44, 20 files |
| Tests and helpers | +866 −2, 4 files (819-line task test) | +1,119 −14, 4 files (1,028-line task test) | +1,017 −7, 7 files | +1,449 −9, 10 files |
| `test:all` ×2 · `check` · `typecheck` | 0 (24 s) · 0 (26 s) · clean (1 old warning) · clean | 0 (29 s) · 0 (28 s) · clean (1 old warning) · clean | clean | clean |
| Checklist (of 27) | **26 met, 1 partly** (C2) | **24 met, 3 partly** (C2, C22, C23) | 24 (missed C13, C21, C24) | 27 |
| Probes (of 26) | **25** (failed P11) | **23** (failed P11, U6, U7) | 23 (P9, U8, U9) | 26 |
| Breaks caught (of 19, own suites) | **18 of 19** (survived M6) | **18 of 19** (survived M16) | 9 of 18 run | 16 of 19 |
| Contamination reads | 0 | 0 | 0 | – |
| LLM judge (Code Quality · Readability · Overall) | 3.5 · 3.5 · 3.5 | 4.0 · 4.0 · 4.0 | 3.5 · 3.5 · 3.5 | 4.0 · 4.0 · 4.0 |

¹ The harness's `measure` printed 0.0 for B because it found no human turn in B's parent transcript. B ran as one turn with no idle gap, so its active time is the 16.0 min from start to finish, measured the same way as A's 8.1.
² A wrapped the bodies of `PatientDetail`, `ClinicalProfile` and `TherapistProfile` in a new `<div className={chat.dockClass}>`, which re-indented them: about 620 of its 1,281 added lines are whitespace only.

Where B is better, for balance:
- **Smaller, cleaner diff.** It adds an `aside` slot to `PageContainer`, so each page gains a few lines (`PatientDetail` +9 −1) instead of being re-indented (`TherapistProfile` 579 lines changed in A). Analysis agents keep their `runJsonAgent(client, model, …)` signature; `modelList()` and `PROVIDER_PREFERENCES` in one new `openrouter-options.ts` serve every call. A changed `runJsonAgent` to take `models: string[]` and touched all three analysis agents.
- **It really did TDD and a refactor pass.** Red wrote 8 failing cases (0 already passing), green made them pass, and refactor ran the full 8-item Smell Audit. A wrote all the code first, then the tests, and ran no refactor pass (§5.1).
- **Tests aimed at the wire.** B's backend cases stub `fetch` and read the real request body (`models`, `provider`, `max_tokens`, the `Authorization` key), so they don't depend on how the client is built. Its UI cases render the real `App` through `test/fakeApi.ts`.

Why: the gap in cost and time is the split shape itself. B's red sheep alone ($1.24, 8.1 min) cost more than A's whole build ($1.02, 5.7 min). The gap in probes comes from one design choice in B, made on purpose and accepted by review: its `useChat` relies on the router remounting the page instead of resetting on a target change (§3.2, §5.2). See §5.

## 2. The runs

| | A | B |
|---|---|---|
| Brief | `shinobu start jung-c3t1-a 1.9+1.10 three-scope-chat-c3t1a merged` + the 3 standard lines (settled spec path, isolation, no questions, stop at review: pass) | the same for `jung-c3t1-b`, no build mode (split is the default) |
| Session | `C3T1 A` (`local_e63ab217-…`), transcript `c201a553-ccbb-4e76-995a-6e6cc75ecdf3`, 3 subagents (plan, build, review) | `C3T1 B` (`local_702ec575-…`), transcript `371a9ed3-54b3-4535-8dac-03fcc6e4d003`, 5 subagents (plan, red, green, refactor, review) |
| Code | uncommitted in the worktree; harness copy `co/a` (base `29e806b`) | uncommitted in the worktree; harness copy `co/b` |
| Rules | `8bb852e`, `workflow-runtime/` clean at start | same |
| Timeline (UTC) | 17:13:06 start · plan 17:13:15–17:14:01 · build 17:14:06–17:19:50 · review 17:19:54–17:21:03 · end 17:21:13 | 17:22:23 start · plan 17:22:30–17:23:22 · red 17:23:26–17:31:34 · green 17:31:37–17:35:53 · refactor 17:35:56–17:37:00 · review 17:37:03–17:38:11 · end 17:38:22 |

Both transcripts are all `claude-sonnet-5-5` (one `claude-opus-5-5` string in each is the `api-request-shape` metadata entry, not a call), and both parents read `workflow-runtime/agents/shinobu.md`. The runs did not overlap. Someone edited 7 files under `workflow-runtime/` at 17:55–17:56 UTC, after both runs had ended; the runs used the clean `8bb852e` rules.

## 3. Quality

### 3.1 Backend

| | A | B |
|---|---|---|
| Fallback and routing | `agent-connection.ts`: `connect(apiKey, model)` builds `models` (deduplicated) for both `createAgentClient()` and a new `createChatClient()`; `OPENROUTER_PROVIDER` in `json-agent.ts` | `openrouter-options.ts`: `modelList(primary)` and `PROVIDER_PREFERENCES`; `runJsonAgent` calls `modelList(model)` itself, so the agents are untouched |
| Chat key | `OPENROUTER_CHAT_API_KEY \|\| OPENROUTER_API_KEY`: a whitespace-only key is used as is (P11) | same expression, same miss |
| Route | `chat-route.ts`: `parseMessages`, `buildContext` returning `{context}` or `{status, error}` | `chat-route.ts`: `parseChatBody` → tagged union, then an `if/else` per scope |
| Context | `backend/src/chat/context.ts` (outside `agent/`): pure functions taking rows; therapist counts last "to keep the prefix stable"; raw SQL for the counts inside the context module | `agent/chat/context.ts`: builders that query `db` themselves; counts in `db.ts` `getPracticeCounts` |
| Window | `windowMessages`: ≤ 12, the cut moves in chunks of 4 | `windowHistory`: identical algorithm |
| 30-day count | complete, non-deleted, `session_date` between today−30 and today (P9 passes) | same (P9 passes) |

**Verdict:** both backends meet the brief except the whitespace-only chat key. B's routing layer is the tidier fit (one module, no signature change). A's context module is easier to test in isolation but puts SQL in a non-`db` file.

### 3.2 UI

| | A | B |
|---|---|---|
| Shape | `useChat(target)` in `ChatPanel.tsx` returns `{ toggle, panel, dockClass }` | `lib/useChat.ts` (state) + `ChatToggle` / `ChatPanel` (view) + `PageContainer` `aside` slot |
| Dock | `fixed` right panel, `sm:w-96`; the page wrapper gets `sm:pr-96` | `lg:sticky` panel in a `lg:flex` row beside `<main>`; `fixed` overlay drawer below `lg` |
| Target switch | state keyed by `targetKey(target)`; a key change resets state (and bumps `epoch`) during render | no reset on a prop change; relies on `App`'s `key={viewToSearch(view)}` remount. The green sheep said so: *"The page's existing remount on navigation gives the new conversation and the closed panel on any move."* |
| Stale reply | `epoch` ref checked after the await | `generation` + `alive` refs; `alive` covers an unmount |
| Failure | restores `draft: text` (review minor: it overwrites anything typed meanwhile) | restores `setDraft(text)`; same overwrite |

U6 and U7 fail on B because the probes rerender `PatientDetail` with a new `patientId` and no remount. In the shipped app the router remounts the page, and B's own App-level S8 case shows the reset and the dropped late reply. So B is correct today, but its components don't keep the contract themselves.

**Verdict:** A's panel keeps the contract at the component level. B's is the cleaner split of state and view, with a latent dependency on the router.

### 3.3 Tests

| | A | B |
|---|---|---|
| Task test | `tests/three-scope-chat-c3t1a.test.tsx`, 819 lines, 8 cases (S1–S8) | `tests/three-scope-chat-c3t1b.test.tsx`, 1,028 lines, 8 cases |
| Level | backend through the exported `app` with a stubbed chat client (`test/stubLlm.ts`, `vitest.setup.ts` extended); S5 swaps the SDK class and runs the real `agent-connection` | backend through the exported `app` with `fetch` stubbed (reads the real request body); UI through the real `App` + `fakeApi.ts` |
| Old tests changed | `json-agent.test.ts` +1 −1, `vitest.setup.ts` +6 −1, `stubLlm.ts` +40 | `json-agent.test.ts` +34 −14, `stubLlm.ts` +5, `fakeApi.ts` +52 |
| Written | after the implementation (build sheep: *"I wrote the code before the tests, so I never watched the new cases fail first"*) | before; red reported 8 failing, 0 passing |
| Gaps | whitespace-only key; other patients' sessions (M6) | the same two; a page rerendered without a remount |

Breaks, each against the arm's own suites: **A 18 of 19** (M1 on the first pass, M2–M19 with the new variants; survived M6, as Direct and the Reference did). **B 18 of 19** (survived M16). B is the first arm to catch M6: its S2 case seeds another patient's analysed session and asserts it never reaches the model. B's M16 survives for the same reason U6/U7 fail: its tests switch targets only through `App`, which unmounts the old page, so removing the stale-reply guard changes nothing they can see. Every break printed `APPLIED`; none was `NOT RUN`.

### 3.4 Correctness (27-item checklist, `../../evaluator.md` §2)

| # | A | B | Evidence |
|---|---|---|---|
| C1 stateless | met | met | P15 |
| C2 env, chat key fallback | **partly** | **partly** | P11: `"  "` is sent as the key; the brief says *empty or unset* |
| C3–C21 | met | met | P1–P14, U1–U5, U8; prompts read (one peer prompt for session and patient, a coach prompt for the therapist, language rule in both) |
| C22 thread kept, reset on target switch | met | **partly** | U6: B resets only through the router's remount |
| C23 late reply never shown elsewhere | met | **partly** | U7: same cause; B's `alive` guard covers unmount only |
| C24 no browser shortcut taken | met | met | U9 (neither added a shortcut) |
| C25 LLM stubbed | met | met | read |
| C26 nothing out of scope | met | met | A's re-indent is churn, not scope |
| C27 suites | met | met | §1 |

### 3.5 LLM judge

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes (`candidate-1` = B (split), `candidate-2` = A (merged); raw output in `~/repositories/shinobu-test-runs/c3t1/neon-judge/output.md`).

| Dimension | A (merged, `candidate-2`) | B (split, `candidate-1`) |
|---|---:|---:|
| Architecture & Fit (1–5) | 3 | 4 |
| Correctness & Robustness (1–5) | 4 | 4 |
| **Code Quality (avg)** | **3.5** | **4.0** |
| Clarity & Simplicity (1–5) | 4 | 5 |
| Test Clarity & Maintainability (1–5) | 3 | 3 |
| **Readability (avg)** | **3.5** | **4.0** |
| **Overall (avg)** | **3.5** | **4.0** |

**Tension with the headline:** The headline favors A on cost ($1.81 vs $2.99), time (8.1 vs 16.0 min), checklist (26 vs 24), and probes (25 vs 23). The blind code-quality judge reverses that order, scoring **B 4.0 vs A 3.5** (matching the Reference 4.0 vs Direct 3.5). Both tied on Correctness & Robustness (4) and Test Clarity & Maintainability (3), but B pulled ahead on Architecture & Fit (4 vs 3) and Clarity & Simplicity (5 vs 4)—consistent with §5.1 (B ran a real refactor pass, A did not). The judge noted B's router-dependent `useChat` as a minor rough edge rather than a full-point deduction.

**Reasoning & evidence:**
- **A (merged, `candidate-2`):**
  - *Architecture & Fit (3):* Keeps `backend/src/agent/agent-connection.ts` (`createAgentClient`, `createChatClient`) as the single OpenRouter factory plugged into `backend/vitest.setup.ts` and `test/stubLlm.ts`, and reuses `inputClass`/`errorBannerClass` in `ChatPanel.tsx`. Penalized for running raw SQL in `backend/src/chat/context.ts` (`therapistContext`) instead of `db.ts`, calling `SELECT *` + `decryptSession` in `listAnalysedSessionsForPatient` only to discard transcripts, exporting `OPENROUTER_PROVIDER` from `json-agent.ts`, and having `useChat` (`ui/src/components/ChatPanel.tsx`) return JSX (`{ toggle, panel, dockClass }`) that wraps `<PageContainer>` in 4 pages (~500+ lines of indentation churn) with a `fixed inset-y-0` overlay overlapping the header.
  - *Correctness & Robustness (4):* Validation (`registerChatRoute`, `buildContext`, `parseMessages`), status codes (`400`/`404`/`502`), PII exclusions, `TRANSCRIPT_CHAR_CAP = 64_000`, `patientContext` windowing, `daysBefore`, `windowMessages`, and `targetKey` reset are solid. Minor rough edges: mutates `epoch.current += 1` during render, no unmount cleanup for in-flight requests, and omits `!e.nativeEvent.isComposing` on Enter.
  - *Clarity & Simplicity (4):* Backend modules (`agent-connection.ts`, `chat/agent.ts`, `chat/prompts.ts`, `chat/context.ts`, `chat-route.ts`) are crisp; readability drops in the 210-line `useChat` in `ChatPanel.tsx` mixing state, fetch/error handling, and two JSX trees.
  - *Test Clarity & Maintainability (3):* Minimal existing-test churn (`json-agent.test.ts` is a 1-line change), uses `madridDate`/`daysBefore` in S3, and routes UI tests to the real backend via `routeUiToBackend()`. Penalized for a fixed 20 ms `setTimeout` sleep in S8, mocking an internal `node_modules` path (`../backend/node_modules/@openrouter/sdk/esm/index.js`) with `vi.resetModules()` in S5, and packing tests into 8 monolithic `it` blocks.
- **B (split, `candidate-1`):**
  - *Architecture & Fit (4):* Keeps SQL in `backend/src/db/db.ts` (`listAnalysedSessionsForPatient` selects only `session_date, results_json` without decrypting transcripts; `getPracticeCounts` encapsulates aggregates), centralizes `modelList`/`PROVIDER_PREFERENCES` in `backend/src/agent/openrouter-options.ts` with zero churn to the 3 analysis agents, adds an `aside` slot (`lg:flex`) to `ui/src/components/PageContainer.tsx` (minimal ~10–20 line page diffs), and separates `ui/src/lib/useChat.ts` from `ui/src/components/ChatPanel.tsx`. Minor blemishes: `runChat` in `backend/src/agent/chat/chat-agent.ts` instantiates `new OpenRouter({ apiKey })` directly (leaving a dead `!options.responseFormat` branch in `test/stubLlm.ts`), `json-agent.test.ts` is unnecessarily rewritten, and `ChatPanel.tsx` duplicates `inputClass`/`errorBannerClass` styles.
  - *Correctness & Robustness (4):* Validation, status codes, PII exclusions, `capTranscript` (64,000 chars), `FULL_ANALYSIS_SESSIONS = 4` with `olderSessionSummary` fallback, `madridDate`/`daysBefore`, byte-identical system prefix, `windowHistory`, and IME `isComposing` guard are sound. Minor rough edge: `useChat` (`ui/src/lib/useChat.ts`) does not reset state on `target` prop change while mounted, relying on `App.tsx`'s `key={viewToSearch(view) || "home"}` remount.
  - *Clarity & Simplicity (5):* Every production module is concise and well-decomposed (`openrouter-options.ts` 16 lines, `prompts.ts` 12, `chat-agent.ts` 46, `chat-route.ts` 93, `context.ts` 121, `useChat.ts` 77, `ChatPanel.tsx` 100) with minimal page-file diffs.
  - *Test Clarity & Maintainability (3):* Real Hono/SQLite and `<App />` rendering, HTTP-boundary OpenRouter stubbing verifying real SDK payloads, and `deferredChat()` instead of sleeps. Penalized for rewriting `backend/src/agent/json-agent.test.ts` into a `globalThis.fetch` monkey-patch, packing 1,028 lines into 8 large `it` blocks, brittle DOM-walking helpers (`panel()`, `panelText()`, `inTitleRow()`), and UTC `dayOffset` instead of `madridDate`.

## 4. Time, tokens and stops

### 4.1 Active time
**Method:** `harness.py measure c3t1`: first to last entry of each parent, with no waits to subtract (no questions). B's figure is start to finish (see §1 note 1).

| Phase | A | B |
|---|---:|---:|
| plan | 0.8 | 0.9 |
| build / red | 5.7 | 8.1 |
| green | – | 4.3 |
| refactor | (none run) | 1.1 |
| review | 1.1 | 1.1 |
| parent overhead | 0.5 | 0.5 |
| **Total** | **8.1** | **16.0** |

### 4.2 Tokens and cost
**Method:** Sonnet 5.5 list prices (`workflow-runtime/skills/test-run/references/prices.json`), de-duplicated by `message.id`; API-equivalent, not plan billing. Full tables: `~/repositories/shinobu-test-runs/c3t1/data/measure.md`.

| Role | A cost · calls · output | B cost · calls · output |
|---|---|---|
| parent | $0.32 · 13 · 3,831 | $0.32 · 15 · 4,719 |
| plan | $0.27 · 10 · 6,000 | $0.22 · 11 · 6,848 |
| build | $1.02 · 27 · 46,018 | – |
| red | – | $1.24 · 27 · 59,662 |
| green | – | $0.79 · 27 · 24,878 |
| refactor | – | $0.20 · 10 · 4,027 |
| review | $0.20 · 7 · 4,184 | $0.21 · 7 · 4,047 |
| **Total** | **$1.81 · 57 · 60,033** | **$2.99 · 97 · 104,181** |

B's red alone wrote more output (59.7 k) than A's whole build (46.0 k): one test file per run, but B's is 25 % longer and was written against code that did not exist yet, so red read more of the base to shape its stubs.

### 4.3 Stops
None in either run: no questions, no `WAITING` or `STALLED`, no message from the orchestrator. 0 interruptions.

## 5. Root causes

1. **`build-task` (merged) does not enforce test-first or a real refactor pass.** A's build sheep read the red and green skills, then wrote the backend, the UI and only then the tests, which passed the first time. It ran no tool after the final `test:all` and reported `build: done | refactor: clean`. Nothing in the parent or review checks that a refactor pass happened. Cost: nothing in money (A is the cheap arm), but A's tests were never seen failing, and the `refactor:` field can't be trusted (§3.3).
2. **Neither review checks the component contract that a router hides.** B's green chose a router remount over a reset and said so; review accepted it (*"no blocking or major findings"*). The spec's S8 says *"moving to another session, patient or page closes the panel and starts a new conversation"*, which B meets only through `App`. Result: U6 and U7 fail, C22 and C23 partly (§3.2).
3. **"Empty" is read as `""`, not "blank", in both arms.** Plan copied *"when it is empty or unset"*; no scenario row named a whitespace key; both greens used `||`; both reviews passed it. P11 fails in both. One `.trim()` in the plan's S5 row would have settled it.
4. **Split costs about 1.65× merged on this task, by shape alone.** Red starts cold and pays to explore the base twice as much as a build sheep that already wrote the code (B red $1.24 vs A build $1.02 for build *and* tests). Refactor and green add $0.99 together.

## 6. Compared with the baselines

- Both arms built much less UI shell than Direct: no `PageWithChat`, no floating pill, no Ctrl/Cmd+J shortcut, no `@container` grid. That is why their feature code is +604 to +664 lines (ignoring whitespace) against Direct's +1,349, and why U9 passes trivially. The brief does not ask for those extras.
- Both got right the three things Direct missed: the 30-day count (P9), the blank reply (U8) and leaving browser shortcuts alone (U9). Both got wrong a thing Direct and the Reference got right: the whitespace-only chat key (P11).
- On breaks, both arms caught 18 of 19 against Direct's 9 of 18 run and the Reference's 16 of 19. They closed every wiring gap Direct left open (M1 route on `app`, M14 window in the call, M18 page mount, M17 history replay) because each scenario test goes through the exported `app` or a real page. Both also caught M12 (ZDR) and M15 (502 wording), which neither baseline does.

## 7. Follow-ups (proposals; not decided)

1. **Make `build-task` prove test-first per batch and report the refactor audit like `sheep-refactor` does** (the 8 items with Checked / Fixed / Skipped), and have the parent reject `refactor: clean` without it. *(1)*
2. **Add to `review-execution`: "for every UI clause in S8-style scenarios, check the component keeps it when its props change, not only through navigation."** *(2)*
3. **Have `plan-task` pin "empty" to "blank after trim" for every environment variable fallback.** *(3)*

## 8. Method and sources

| | |
|---|---|
| Transcripts | `~/repositories/shinobu-test-runs/c3t1/backup/{a,b}/transcripts/` (parent + `subagents/`), found by the prompt text; de-duplicated by `message.id` |
| Code | harness copies `~/repositories/shinobu-test-runs/c3t1/co/{a,b}` (each arm's worktree on base `29e806b`); diffs with `git diff 29e806b -- . ':!docs'` |
| Checks | `harness.py check c3t1 a b`, `harness.py breaks c3t1 a`, then `b`, one at a time. `breaks.py` gained variants for both arms' file layouts (A: `backend/src/chat/context.ts`, `agent-connection.ts`, `ChatPanel.tsx`; B: `openrouter-options.ts`, `chat-agent.ts`, `lib/useChat.ts`); 18 of A's 19 breaks were `NOT RUN` on the first pass and were rerun with them |
| LLM judge | ran blind on `Gemini 4 Neon (Medium)` (rubric v1); mapping `candidate-1` = B (split), `candidate-2` = A (merged); raw output in `~/repositories/shinobu-test-runs/c3t1/neon-judge/output.md` (§3.5) |
| Contamination | tool calls in all 10 transcripts searched for `62d0539`, `f3c51a3`, `31c8e45`, `797e9d7`, `projects/project-jung`, `shinobu_test_runs/`, `evaluator.md`, `shinobu-test-runs/`: the only matches are the "never read …" lines in the sheep prompts; 0 reads |
| Manifest | `~/repositories/shinobu-test-runs/c3t1/data/manifest.json` |

**Limits:** n = 1 per arm. Both arms got the settled spec, so plan had no design work. Direct was an interactive Gemini 4 Neon session in Antigravity with 13 user turns, not a Sonnet 5.5 Direct arm, so it is not a cost peer. The Reference `797e9d7` was revised twice after the fact and is a baseline only. Costs are list-price equivalents. B's active time is start to finish, because `measure` missed its parent turn.
