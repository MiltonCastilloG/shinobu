# Test Run 11 on case 3 (`tr11c3`) report: Shinobu B with H3 (merged `plan` + `red`), on jung 1.9 + 1.10 `three-scope-chat`

Date: 2026-12-14, 21:34 → 21:51 UTC. A B-only run of the H3 rules from Test Run 11 (uncommitted on top of `f1bc2d1`; single mode, `merged` removed), run in parallel with `tr11c2` (test case 2). Same task, base and settled spec as Case 3 Test 1, so the baseline is **C3T1 B** ([`CASE_3_TEST_1.md`](../case-3-test-1/CASE_3_TEST_1.md)). No Direct arm and no `breaks` were run.

**Implementation:** `claude-sonnet-5-5` (medium effort, bypass permissions) in **Claude Code**, session `ee7d0b9c-750a-4cdc-ba2f-5d11f4c461f0`. **LLM judge:** run in Antigravity as Gemini 4 Neon (Medium), rubric v1, blind, but its output header names the model `gemini-3.1-pro` (see §8: confirm before adopting the score).

**Human verdict:** _TODO: ask the user._

**Headline:** **H3 was cheaper and passed one more probe, but scored lower on code quality.**
- **Cost and time:** $2.57 in 17.4 min, against C3T1 B's $2.99 in 16.0 min (−$0.42, −14%; +1.4 min).
- **Pipeline:** clean, with 4 sheep against 5, 0 handbacks and 1 review round.
- **Probes:** 24/26 against 23/26. U7 now passes; P11 and U6 still fail.
- **LLM judge:** **3.0 / 4.0 / 3.5** against C3T1 B's 4.0 / 4.0 / 4.0. C3T1 B's same diff scored 4.0 again, so the judge did not drift on this case.
- **Why the judge marked it down:** green's design, not the merge.
  - It put the chat context and the model call in `routes/` instead of `agent/`.
  - It counted the last 30 days in UTC instead of with `madrid-time`.
  - Its `ChatDock` wrapper re-indented four pages: +1,205 −597 feature lines, only +622 −14 ignoring whitespace.
  - It marks the whole page `aria-hidden` while the panel is open. That hides the panel's own toggle, which is why U6 fails. Review called it **minor** and the run stopped at `review: pass`.

---

## 1. Summary

| | **TR11C3 B (H3)** | C3T1 B (baseline) | Delta |
|---|---:|---:|---:|
| Result | `review: pass`, uncommitted | `review: pass`, uncommitted | |
| **Cost / active time** | **$2.57 / 17.4 min** ¹ | $2.99 / 16.0 min ¹ | **−$0.42 / +1.4 min** |
| API calls / transcripts | 81 / 5 | 97 / 6 | −16 / −1 |
| Output tokens | 92,986 | 104,181 | −11,195 |
| Sheep | 4 (plan, green, refactor, review) | 5 (plan, red, green, refactor, review) | −1 |
| Questions / stops / handbacks / review rounds | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1 | |
| Scenarios / task cases | 8 / 8 | 8 / 8 | |
| Feature code (no `docs/`) | +1,205 −597, 14 files (**+622 −14 ignoring whitespace**) | +627 −31, 17 files (+604 −8 ignoring whitespace) | |
| Tests and helpers | +864, 1 file (864-line task test); **0 old test files changed** | +1,119 −14, 4 files (1,028-line task test) | −255 lines |
| `test:all` ×2 · `check` · `typecheck` | 0 (34 s) · 0 (40 s) · 1 old warning · clean | 0 (29 s) · 0 (28 s) · 1 old warning · clean | |
| Probes (of 26) | **24** (failed P11, U6) | 23 (failed P11, U6, U7) | +1 |
| Breaks (of 19) | not run | 18 | – |
| LLM judge: Code Quality / Readability / Overall | **3.0 / 4.0 / 3.5** | 4.0 / 4.0 / 4.0 (re-test: same) | **−1.0 / 0.0 / −0.5** |

¹ For both runs, `measure` printed 0.0 active minutes because it found no human turn in the parent transcript. Each run was one turn with no idle gap, so active time is start to finish: 21:34:20 → 21:51:46.

### Cost by sheep vs C3T1 B

| Sheep | TR11C3 B: cost · wall · calls · output | C3T1 B: cost · active · calls |
|---|---|---|
| parent (Shinobu) | $0.31 · – · 14 · 4,424 | $0.32 · 0.5 · 15 |
| `sheep-plan` (plan + red) | **$1.18 · 7.5 min · 27 · 56,805** | plan $0.22 · 0.9 + red $1.24 · 8.1 = **$1.46 · 9.0 min** |
| `sheep-green` | $0.67 · 5.8 min · 21 · 24,052 | $0.79 · 4.3 · 27 |
| `sheep-refactor` | $0.21 · 1.6 min · 10 · 3,440 | $0.20 · 1.1 · 10 |
| `sheep-review` | $0.20 · 2.0 min · 9 · 4,265 | $0.21 · 1.1 · 7 |
| **Total** | **$2.57 · 17.4 min** | **$2.99 · 16.0 min** |

The merge saved $0.28 and 1.5 min on plan + red. Green, review and refactor together ran 2.9 min longer at about the same cost: `tr11c2`'s suites were running on the same machine at the time (§8).

Where TR11C3 B is better, for balance:
- **Cheaper,** with one fewer sheep and none of red's cold start.
- **One more probe:** U7 (a late reply is dropped after a patient switch) passes.
- **Tests:** 4 against 3 from the judge. It changed no existing test file and checks the real OpenRouter request at the `fetch` level. C3T1 B rewrote `json-agent.test.ts` (+34 −14).

Why it lost on quality: see §5.2. In short, nothing in H3 shapes green's architecture, and on this run green chose worse than C3T1 B's green.

## 2. The run

| | |
|---|---|
| Brief | `shinobu start jung-tr11c3-b 1.9+1.10 three-scope-chat-tr11c3b` plus the harness's standard lines: the settled spec path, copied *"word for word, then add the Scenarios and whatever Design still needs"*; isolation; no questions; stop at review: pass |
| Session | `TR11C3 B` (`local_b9e664ba-…`), transcript `ee7d0b9c-750a-4cdc-ba2f-5d11f4c461f0`, 4 subagents |
| Code | `worktrees/jung-tr11c3-b-three-scope-chat-tr11c3b`, branch `feature/three-scope-chat-tr11c3b`, uncommitted; harness copy `co/b` on base `29e806b` |
| Rules | `f1bc2d1` + the uncommitted H3 changes in `workflow-runtime/` (the same as TR11 and `tr11c2`) |
| Timeline (UTC) | 21:34:20 start · plan 21:34:30–21:42:00 · green 21:42:05–21:47:54 · refactor 21:47:57–21:49:34 · review 21:49:37–21:51:36 · 21:51:46 end |

**Overlap:** `tr11c2` ran on the same machine from 21:34 to 21:48.

## 3. Quality

### 3.1 Backend

| | TR11C3 B | C3T1 B |
|---|---|---|
| Fallback and routing | `agent/openrouter-options.ts` (16 lines), shared by `json-agent.ts` and a new `createChatClient` in `agent-connection.ts` | `openrouter-options.ts` with `modelList` / `PROVIDER_PREFERENCES` |
| Context and model call | `routes/chat-context.ts` (118 lines) and `routes/chat-route.ts` (105), with `client.chat.send` called from the route | `agent/chat/{prompts,context,chat-agent}.ts`, with the route doing only HTTP |
| 30-day count | `getPracticeCounts` in `db.ts`: five `COUNT(*)` queries on SQLite's UTC `date('now')` (green's choice: *"The last-30-days count uses SQLite's clock"*) | two queries using `madridDate` / `daysBefore` |
| Chat key | `OPENROUTER_CHAT_API_KEY \|\| OPENROUTER_API_KEY`, so a whitespace-only key is used as is (P11: *expected '  ' to be 'MAIN-KEY'*) | same miss |
| Transcript cap | 64,000 characters | head + tail `capTranscript` |

**Verdict:** correct against every backend probe except P11, the same miss as C3T1 B. The layering is weaker: prompt assembly and the model call sit in `routes/`. The time zone choice passes P9, but it isn't the project's convention.

### 3.2 UI

| | TR11C3 B | C3T1 B |
|---|---|---|
| Shape | `ChatDock.tsx` (203 lines): a render-prop wrapper around each page's `PageContainer`, holding state in the dock with an uncontrolled textarea | `lib/useChat.ts` + `ChatPanel.tsx` + a `PageContainer` `aside` slot |
| Page diffs | `PatientDetail.tsx` +293 −273 and `TherapistProfile.tsx` +298 −277, nearly all re-indentation (+23 −3 and +27 −6 ignoring whitespace); `SessionDetail.tsx` uses a different `const page = …` pattern | a few lines per page |
| Accessibility | `aria-hidden={open \|\| undefined}` on the page wrapper (`ChatDock.tsx:187`) hides the whole visible page, including the toggle in its title row, whenever the panel is open | no such wrapper |
| In-flight turn | Send disabled; **Clear chat stays enabled**, and the late reply restores the cleared history. Closing and reopening the panel mid-turn resets the `busy` guard | `generation` + `alive` refs |
| Target switch | the panel is removed from the page when closed, and the page resets on navigation; U7 passes | relies on the router's remount; U6 and U7 failed |

**Why U6 fails:** U6 opens the panel and then looks for the toggle by role. The DOM dump shows `<div aria-hidden="true" class="min-w-0 flex-1">` around `<main>`, so the "Patient chat" button isn't in the accessibility tree: *Unable to find role="button" and name `/patient chat/i`*. Review listed this as the first of its two **minor** findings. It hides the panel's own control from a screen reader, so "minor" understates it.

**Verdict:** the UI behaves well on target switches, better than C3T1 B's. Its shape is heavier, it has a real accessibility defect, and Clear chat races with an in-flight turn.

### 3.3 Tests

- **Task test:** `tests/three-scope-chat-tr11c3b.test.tsx`, 864 lines, 8 cases (S1–S8), no sleeps.
  - Backend cases lift the global agent-connection mock and stub `fetch`, then read the real request (`models`, `provider`, `max_tokens`, `reasoning`, `temperature`, auth header).
  - UI cases render the real pages.
  - Plan's defaults name this choice.
- **Old tests:** none changed. Plan's one probe file, `tests/zz-proto.test.tsx` (21:36, a check of how to stub the wire), was deleted before the end.
- **Re-run in the scratch copy:** `test:all` exit 0 twice (34 s, 40 s), `typecheck` clean, `check` one old warning. During the run, review saw one `App.test.tsx` timeout under full-suite load, which passed alone. It did not recur in either re-run.
- **Gaps:**
  - No whitespace-key case (P11).
  - No check that the page stays accessible while the panel is open (U6).
  - No Clear-during-flight case.
  - A local `fetch` interception with a hard-coded `PENDING_SESSION_ID = 9001`, instead of extending `test/fakeApi.ts`.

### 3.4 Correctness against the spec

24 of 26 probes pass. Missed:
- **P11:** the chat key falls back to the main key only when it is `""`, not when it is blank.
- **U6:** after the panel opens, the page and its toggle are hidden from assistive technology.

The spec's §6 asks for a panel *"docked at the side of the page"* beside a usable page, and `aria-hidden` contradicts that. The checklist (`evaluator.md`) wasn't scored for this run.

### 3.5 Code quality & readability (LLM judge)

Judge: run in Antigravity as Gemini 4 Neon (Medium), rubric `v1`, blind (`~/repositories/shinobu-test-runs/tr11c3/neon-judge/output.md`). The output header says `Judge: gemini-3.1-pro` (§8). Candidate 1 = TR11C3 B, Candidate 2 = C3T1 B (the same file as `c3t1/neon-judge/candidate-1.diff`).

| Dimension | TR11C3 B | C3T1 B (re-test) | C3T1 B (recorded) |
|---|---:|---:|---:|
| Architecture & Fit | 3 | 4 | – |
| Correctness & Robustness | 3 | 4 | – |
| **Code Quality** | **3.0** | 4.0 | 4.0 |
| Clarity & Simplicity | 4 | 5 | – |
| Test Clarity & Maintainability | 4 | 3 | – |
| **Readability** | **4.0** | 4.0 | 4.0 |
| **Overall** | **3.5** | 4.0 | 4.0 |

- **TR11C3 B:**
  - *Architecture (3):* reuses `agent-connection.ts` and extracts `openrouter-options.ts`. Marked down for prompt assembly and `client.chat.send` sitting in `routes/`, the UTC count in `getPracticeCounts`, the render-prop `ChatDock` that re-indents three pages while `SessionDetail.tsx` uses another pattern, and `aria-hidden` on the page wrapper.
  - *Correctness (3):* validation, `slidingWindow`, PII exclusion and the generic 502 are solid. Marked down for the UTC dates, `aria-hidden`, and no request-generation guard in `ChatPanel.send()`, so Clear chat is overwritten by the late reply.
    - The judge also said `sessionSystemPrompt` doesn't guard `results_json === null`. **That is wrong:** `chat-context.ts:52` reads `session.results_json ? JSON.parse(…) : null`.
  - *Clarity (4):* concise backend modules; `ChatDock` mixes refs, lifted state and a render prop.
  - *Tests (4):* clear S1–S8 with wire-level assertions, no sleeps and no old-test edits. Minor: ad-hoc `fetch` interception with `PENDING_SESSION_ID = 9001`, and small quirks in S4, S5 and S8.
- **C3T1 B:** 4 / 4 / 5 / 3.
  - Praised for its `agent/chat/` layering, Madrid-time counts, the `PageContainer` `aside` slot and the `useChat` / `ChatPanel` split.
  - Marked down on tests for rewriting `json-agent.test.ts` and for the reseeding in S7.

## 4. Time, tokens and stops

### 4.1 Active time

**Method:** start to finish of the single parent turn (21:34:20 → 21:51:46 = **17.4 min**), because `measure` found no human turn (§1 note 1). There were no waits.

| Phase | Min | Note |
|---|---:|---|
| plan (plan + red) | 7.5 | |
| green | 5.8 | C3T1: 4.3. `tr11c2` was running its own suites at the same time |
| refactor | 1.6 | |
| review | 2.0 | |
| parent overhead | 0.5 | |

### 4.2 Tokens and cost

**Method:** Sonnet 5.5 list prices (`references/prices.json`), de-duplicated by `message.id`; API-equivalent, not plan billing.

| Input | Output | Cache read | Cache write | Calls | Cost |
|---:|---:|---:|---:|---:|---:|
| 174 | 92,986 | 6,482,441 | 372,313 | 81 | $2.57 |

Plan's 56,805 output tokens are 61% of the run's output. Most of them are the 864-line test file plus the full spec it copied into `spec.md` (8.8 KB). Plan's prompt carried the spec path, not the spec (1,365 characters).

### 4.3 Every stop

| # | UTC | Who | Why | Within rules? | Avoidable? |
|---|---|---|---|---|---|
| – | – | – | none | – | – |

0 interruptions.

## 5. Root causes

1. **The harness prompt overrode the thin spec, so this run tested only the merge.** Case 3's `case.json` prompt still says to copy the spec *"word for word, then add the Scenarios and whatever Design still needs"*, as case 2's does (see `CASE_2_TEST_2.md` §5.1). Here `spec.md` holds the whole brief under `## Overview` plus *"Defaults picked while planning"*. It has no Scenarios section; the scenarios live in the test file. Green saw the full brief, so TR11's loss of the Design isn't the cause of the quality drop.
2. **Nothing in H3 (or B) shapes green's architecture, so quality follows green's choices from run to run.** The spec fixes behaviour, not layering. C3T1 B's green put the chat in `agent/chat/` and used a `PageContainer` slot. This run's green put it in `routes/` and wrapped each page in a render prop. Neither choice is pinned by the spec, a test or a rule. Refactor's smell audit didn't flag the layering or the re-indent churn. It made *"three small cleanups"*, $0.21. Cost: −1.0 Code Quality on the judge. One run of each can't separate this from noise.
3. **Review's severity for accessibility is too low, and the pipeline stops at `pass` with minors open.** `aria-hidden` on a visible, usable page, the panel's own toggle included, breaks the page for screen-reader users. Review rated it minor, so the run ended without a fix. It cost U6 and a point of the judge's Architecture and Correctness. The Clear-chat race went the same way.
4. **"Empty" still means `""`, not blank (P11).** C3T1 §5.3 found this already. H3 didn't change it, and the same `||` fallback came back.
5. **The merge saved red's cold start here too.** Plan + red cost $1.18 in 7.5 min against $1.46 in 9.0 min, with one deleted wiring probe and no prototype implementation. Compare TR11 on case 1, where an unrequested prototype made the merged plan cost more.

## 6. Compared with the baseline

- **Cost:** −$0.42 (−14%), all of it from merging plan and red. Time: +1.4 min, with green slower while `tr11c2` shared the machine.
- **Probes:** +1 (U7). U6 still fails, now for a different reason: hidden by `aria-hidden` here, against no reset without a remount in C3T1 B.
- **Judge:** −0.5 Overall, all of it in Code Quality (−1.0). Readability held, with tests better and clarity worse.
- **C3T1 B is still better on:** layering, Madrid-time counts, the `PageContainer` slot that keeps page diffs small, and the in-flight guards.

## 7. Follow-ups (proposals; not decided)

1. **Change case 3's start prompt the way TR11 changed case 1's** and rerun, so the thin spec is actually tested here. *(1)* The prompt change is already done: `case.json` was edited at 22:12 UTC on 2026-12-14, after this run, and is uncommitted. The rerun is still open.
2. **In `review-execution`, rate as major any change that hides visible, usable content from assistive technology** (`aria-hidden` or `inert` on non-overlay content). That would have sent U6's defect back to green. *(3)*
3. **Give `sheep-refactor`'s audit two more smells: domain logic in `routes/` when the project has a layer for it, and whitespace-only churn in files the task barely changes.** *(2)*
4. **Have `plan-task` pin "empty" to "blank after trim" for environment-variable fallbacks** (C3T1 follow-up 3, still open). *(4)*

## 8. Method and sources

- **Transcripts:** `~/.claude/projects/-home-castlemill-repositories-shinobu/ee7d0b9c-750a-4cdc-ba2f-5d11f4c461f0.jsonl` plus 4 subagents, backed up to `~/repositories/shinobu-test-runs/tr11c3/backup/b/transcripts/`. Every call was `claude-sonnet-5-5` (81 calls).
- **Measure:** `python3 harness.py measure tr11c3` → `tr11c3/data/measure.md`. Active time was taken by hand from the first and last timestamps (§1 note 1).
- **Checks:** `python3 harness.py check tr11c3 b` in `tr11c3/co/b` (base `29e806b` plus the backed-up diff); output in `data/check-b*.{txt,log}`. The U6 cause comes from the DOM dump in `data/check-b-probes.log`. `breaks` were skipped on purpose.
- **LLM judge:** inputs in `tr11c3/neon-judge/`: the task text is byte-identical to C3T1's judging; the diff excludes `current-task/` and `docs/`, with `-tr11c3b` masked; the mapping is in `mapping.json`.
  - **The output header names `gemini-3.1-pro`, not Gemini 4 Neon.** The canonical-model rule (`../../../docs/running-a-test.md`) records only Neon scores. Confirm which model ran before adopting these numbers.
  - The C3T1 B re-test matching its recorded 4.0 on every average fits Neon, but it doesn't prove it.
- **Limits:**
  - One run of a stochastic pipeline.
  - Costs are list-price equivalents.
  - Active time includes tool runtime while `tr11c2` ran in parallel.
  - Breaks and the checklist were not scored.
  - The judge made one factual error (`results_json`), noted in §3.5.
