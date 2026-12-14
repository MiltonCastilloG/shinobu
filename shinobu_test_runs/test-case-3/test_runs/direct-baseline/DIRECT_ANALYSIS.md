# Direct baseline: Antigravity session `c61403c5` on jung 1.9 + 1.10 `three-scope-chat`

Date of the session: 2026-12-12 10:18 → 2026-12-14 15:01 UTC (steps 0–345). Measured on 2026-12-14. One interactive Antigravity session on **Gemini 4 Neon (Medium)** built the three-scope stateless chat, its docked side panel and the shared OpenRouter fallback, with two subagents (an independent review and a UX study) that the user asked for. The user pushed the result as `62d0539` + `f3c51a3` on jung's `dev`. That code, without `docs/`, is **Direct** in test case 3. Two later polish passes (`31c8e45`, `797e9d7`) are the **Reference / Baseline** and are not scored.

**Headline.** Direct is a complete, working implementation: every suite green twice, `check` and `typecheck` clean, **23 of 26 probes** and **24 of 27 checklist items**. Its three misses are small and specific: the therapist's "sessions in the last 30 days" counts pending and failed sessions, a blank reply shows as an empty bubble, and Ctrl+Shift+J (DevTools) opens the chat. Its weak spot is the tests: its own suites caught **9 of 18** deliberate breaks against the Reference's **16 of 19**. It took **20.1 active minutes** for the task (22.0 with the unrelated doc task), spread over **13 user turns and 53 hours** of wall time, and **16.3 M prompt tokens + 104 k output tokens** including subagents. The LLM judge scored it **3.5** overall, against **4.0** for the Reference.

---

## 1. Summary

| | Direct (`f3c51a3`) | Reference / Baseline (`797e9d7`, not scored) |
|---|---|---|
| Built by | Antigravity session `c61403c5`, Gemini 4 Neon (Medium) | Direct + `31c8e45` + `797e9d7` |
| Active time, task only · whole session | 20.1 min · 22.0 min | – |
| Wall time | 52.7 h | – |
| Prompt tokens (uncached + cached), task only, incl. subagents | 16.31 M (1.10 M + 15.22 M) | – |
| Output tokens, task only, incl. subagents | 104,307 | – |
| API calls, task only (parent + subagents) | 120 (95 + 25) | – |
| User turns · approval stops · subagents | 13 · 2 · 2 | – |
| Feature code | +1,349 −44, 20 files | +1,354 −44, 20 files |
| Tests and helpers | +1,017 −7, 7 files | +1,449 −9, 10 files |
| `test:all` ×2 · `check` · `typecheck` | green ×2 · clean · clean | green ×2 · clean · clean |
| Checklist (27) | 24 | 27 |
| Probes (26) | 23 (failed P9, U8, U9) | 26 |
| Deliberate breaks caught (19, own suites) | 9 of 18 run (M9 not run) | 16 of 19 |
| LLM judge: Code Quality · Readability · Overall | 3.5 · 3.5 · 3.5 | 4.0 · 4.0 · 4.0 |

Cost is not given in dollars: Direct ran on a non-Claude model, and a list-price figure would compare vendors, not workflows (definition §8).

## 2. The session

### 2.1 Where it ran and what it started from

- Antigravity, workspace `/home/castlemill/repositories/shinobu`, editing `projects/project-jung` in place on `dev`.
- Transcripts: `~/.gemini/antigravity/brain/c61403c5-d38a-4a23-a3d0-e0a6ad940f61/.system_generated/logs/transcript.jsonl` (and `transcript_full.jsonl` for truncated fields); subagents `1a07f6fa-8ec6-445a-a8db-f5fb0dab0dd5` (review) and `6521d6c6-b8e5-4c73-8558-ea0a84036b2c` (UX). These are the only two `invoke_subagent` calls (steps 164 and 188).
- The checkout moved twice under it: it started on `28b0b68`, fast-forwarded to `99626bc` (`origin/main`, the "Direction C" UI) at step 197, and to `42cac52` (`origin/dev`) at step 311, each time with a stash and pop. `42cac52` is the parent of the pushed commit and the base of the test case.
- The opening message (step 0) was a full handoff: locked decisions (stateless, five env vars, ZDR routing, no reasoning, prompt caching, sliding window, PII stripping, tone), context rules per scope, the files to touch, tests to write. It asked for the chat **below the content** on the four pages; the side panel came later (§2.2).

### 2.2 Phases

| Phase (steps) | What happened | User turns | Active | Calls | Prompt (uncached + cached) | Output |
|---|---|---:|---:|---:|---:|---:|
| Initial build (0–162) | Read the code and the SDK types; wrote the backend (connection, prompts, context, agent, route, two `db.ts` queries), `ChatPanel` at the bottom of 4 pages, and tests; fixed the test mocks (`vitest.setup.ts`, `stubLlm.ts`) when `json-agent`'s new import broke them; `pnpm check`, `typecheck`, `-r test`, `test:functional` green | 1 | 8.2 | 46 | 4.53 M (0.28 + 4.25) | 40,277 |
| Independent review & 5 fixes (163–186) | On request, a review subagent; it found an **AbortController race on scope switch** (a reply for patient 1 landing in patient 2's panel), no upper bound on the 30-day count, the stub treating chat as a profile call, IME/auto-scroll, test gaps. Asked "Want me to fix all five?"; on "yes", fixed all five | 2 | 4.7 | 8 | 1.26 M (0.03 + 1.24) | 9,681 |
| UX redesign & prompt split (187–285) | Pulled `origin/main`; on request, a UX subagent proposed four placements and recommended **Pattern A, a collapsible docked side panel**; asked for a go-ahead; built `PageWithChat` (docked ≥ 1280 px, drawer below, pill, Esc, Ctrl/Cmd+J), restyled `ChatPanel`, `@container` SOAP grid; widened to 480 px on request; explained the prompts; split out a reflective practice-coach prompt for the therapist scope on request | 5 | 6.5 | 33 | 6.76 M (0.29 + 6.47) | 26,731 |
| *Unrelated 0.6 doc task (286–326)* | *Added a "revise all prompts before bonus" task to `docs/milestones/0.6-therapist-growth.md`; first wrote a stray `docs/TASKS_06.md`, then pulled `origin/dev` and moved it. Out of scope; reported apart* | *2* | *1.9* | *18* | *4.48 M (0.06 + 4.42)* | *5,205* |
| Commit, push & label (327–345) | `git add -A`, committed `62d0539`, pushed; renamed "Practice chat" to "Therapist chat", committed `f3c51a3`, pushed | 3 | 0.8 | 8 | 2.20 M (0.30 + 1.90) | 1,138 |
| **Task only** | | **11** | **20.1** | **95** | **14.75 M (0.90 + 13.85)** | **77,827** |
| Whole session 0–345 | | 13 | 22.0 | 113 | 19.22 M (0.95 + 18.27) | 83,032 |
| *Excluded: post-hoc audit (346–401)* | *Session id, then a test-quality audit that fed `31c8e45`* | *3* | *3.6* | *17* | *5.20 M* | *14,505* |

**Subagents** (both in the task):

| Subagent | Wall | Calls | Prompt (uncached + cached) | Output | Tools |
|---|---:|---:|---:|---:|---:|
| Review (`1a07f6fa`, step 164) | 3.1 min | 17 | 1.17 M (0.12 + 1.06) | 14,160 | 51 |
| UX study (`6521d6c6`, step 188) | 1.8 min | 8 | 0.39 M (0.09 + 0.31) | 12,320 | 27 |

**How the numbers were measured.** From the compact transcripts (`/tmp/claude-1000/s/862303847884/scratchpad/measure_ag.py`, a one-off script): calls are steps with a `model`; prompt = `input_tokens` + `cache_read_tokens` (Antigravity reports the uncached part as `input_tokens`); active time is, for each user turn, the user message's time to the last step before the next user message, summed, so idle gaps between turns are left out and subagent time is inside the turn that waited for it. Steps 211 and 335 came after long gaps and show the whole context as uncached (188 k and 275 k); that is the cache expiring, not new reading.

### 2.3 Stops and steering

13 user turns in steps 0–345. Two were **approval stops the model asked for** (step 169 "Want me to fix all five items now?", step 209 "Ready to implement Pattern A whenever you give the go-ahead"). The rest were the user's own requests: the review, the redesign, "a bit wider", a question about the prompt, the tone change, the 0.6 doc task (two turns), "commit and push", the rename, "commit and push to dev". The model also ended two turns with an offer ("Want to tweak the role…?", "What was the second thing?").

What the human contributed that a one-shot arm will not get: an outside review (which found the one serious bug, the race), the decision to move the chat out of the page flow, a width, a tone for the therapist scope, and a label. The brief for future arms contains the outcome of all of these.

### 2.4 Tool use

209 tool calls in steps 0–345: 67 `read_file`, 50 `run_command`, 50 `edit_file`, 22 `write_file`, 31 `update_focus`, 19 `update_steps`, 2 `invoke_subagent`, 1 `send_message`. Suites it ran: `pnpm check`, `pnpm typecheck`, `pnpm -r test`, `pnpm test:functional`, several times. **It never ran `pnpm test:task` or `pnpm test:all`**, so the task harness was never exercised; it passed anyway (§3).

### 2.5 Contamination

None possible: no solution existed yet. Outside `projects/project-jung` it read only `shinobu-workspace.yaml` and `global-status.json` (orientation). Both subagents referenced only `projects/project-jung`.

## 3. Quality

### 3.1 Suites

Throwaway detached clones (definition §4), and again through the harness (`check tc3cal direct`), agreeing:

| | Direct | Reference |
|---|---|---|
| `test:all` run 1 · run 2 | exit 0, 31 s · exit 0, 30 s | exit 0, 32 s · exit 0, 32 s |
| Backend unit · UI unit | 218 · 163 | 220 · 168 |
| Functional ui · backend · booking-api · booking-ui · task | 33 · 51 · 3 · 1 · 100 | 33 · 53 · 3 · 1 · 100 |
| `typecheck` | exit 0 | exit 0 |
| `check` outside `worktrees/`, as is and with the fix | 200 files, 1 warning (pre-existing) | 201 files, 1 warning |
| `check` inside `worktrees/`, as is · with the fix | 0 files · 200 files | – |

No SQLite first-run flake in any run.

### 3.2 Requirement checklist

24 of 27 (`evaluator.md` §2). Missed:
- **C13** the 30-day count includes pending and failed sessions (`getPracticeSummaryCounts`, `db.ts`: `WHERE deleted_at IS NULL AND session_date >= ? AND session_date <= ?`). The review subagent flagged it as a question ("confirm whether `status = 'complete'` should also apply"); the fix added only the upper date bound. `797e9d7` added the status filter.
- **C21** a blank `{ reply }` is shown as an empty bubble (`ChatPanel.tsx`, `typeof data.reply !== "string"` only). Low impact: the backend already turns a blank model reply into a 502.
- **C24** Ctrl+Shift+J opens the chat and blocks DevTools (`PageWithChat.tsx`, `(e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "j"`).

C21 and C24 were never in Direct's instructions; they come from the Reference's review. C13 resolves an ambiguous word in the handoff. A fair reading: Direct met every requirement it was given except one judgment call.

### 3.3 Probes

23 of 26: P9, U8, U9 fail (one per missed checklist item); everything else passes, including all PII firewalls, the tiering, the OpenRouter routing for chat and analysis, the sliding window, the race (U7), the four page mounts and the multi-turn replay.

### 3.4 Deliberate breaks

19 breaks (`evaluator.md` §4), each followed by the arm's own suites through the harness. **Direct caught 9 of 18 run**; M9 (the 30-day status filter) does not fit, because Direct never had that filter. The Reference caught 16 of 19.

| Survived in Direct | Caught by the Reference with |
|---|---|
| M1 route not registered on the exported `app` | `chat-route.functional.test.ts` |
| M2 `role: system` accepted | a route test case |
| M8 therapist fiscal name in the context | a context test with `saveTherapist` |
| M14 sliding window not wired into `runChatAgent` | a `runChatAgent` test with a long history |
| M17 history not replayed | a multi-turn `ChatPanel` test |
| M18 session chat shown before the analysis is complete | a `SessionDetail` page-mount test |
| M6 other patients' sessions, M12 ZDR off, M15 502 leaks the upstream error | not caught by either |

Direct's catches: readiness (M3), patient name (M4), transcripts (M5), tiering (M7), dedup (M10), chat key (M11), analysis fallback (M13), the race (M16, the test its review asked for), input restore (M19).

### 3.5 Code quality and readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` (the `code-quality-judge` agent) · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes (Candidate 1 = Reference, Candidate 2 = Direct; the judge saw the brief and the two diffs without `docs/`) · 2026-12-14. Same judge model (Gemini 4 Neon) as test cases 1 and 2.

| Dimension | Direct | Reference |
|---|---:|---:|
| Architecture & Fit | 4 | 4 |
| Correctness & Robustness | 3 | 4 |
| **Code Quality** | **3.5** | **4.0** |
| Clarity & Simplicity | 4 | 4 |
| Test Clarity & Maintainability | 3 | 4 |
| **Readability** | **3.5** | **4.0** |
| **Overall** | **3.5** | **4.0** |

The judge's points, condensed:
- **Shared by both (Architecture 4, Clarity 4):** clean repo-aligned layering across `agent-connection.ts` (`OPENROUTER_PROVIDER_PREFERENCES`, `resolveModels`, `createChatClient`), `json-agent.ts` and the three analysis agents wiring `fallbackModel`, `backend/src/agent/chat/{agent,context,prompts}.ts`, `db.ts` queries (`listAnalyzedSessionsForPatient`, `getPracticeSummaryCounts`), `chat-route.ts` with DI, and `ui/src/api/chat.ts`, `ChatPanel.tsx`, `PageWithChat.tsx`, and `ResultsView.tsx` (`@2xl:grid-cols-2`). Minor blemishes: `PageWithChat.tsx` adds an unrequested portaled `floatingPill` alongside the title-row toggle and mounts `ChatPanel` in two separate desktop/mobile branches, so crossing the 1280 px breakpoint unmounts `ChatPanel` and drops in-progress conversation state.
- **Direct, Correctness 3:** the three spec-violating defects (§3.2): `getPracticeSummaryCounts` omits `status = 'complete'`, `ChatPanel.tsx` checks `typeof data.reply !== "string"` without `!data.reply.trim()`, and `PageWithChat.tsx` omits `!e.shiftKey && !e.altKey` on the `Ctrl/Cmd+J` shortcut.
- **Direct, Tests 3:** in-memory DBs in `chat.test.ts` and `chat-route.test.ts` are never closed; `chat-route.test.ts` uses an awkward conditional type (`Parameters<typeof registerChatRoute>[1] extends infer D ...`) instead of importing `ChatRunner`; `json-agent.test.ts` repeats manual `process.env` save/restore boilerplate; `PageWithChat.test.tsx` queries `document.getElementById("test-chat-drawer")` and `.hidden` instead of accessible roles; key behaviors (multi-turn replay, Enter/Shift+Enter, blank replies, mobile overlay, route functional integration) are untested.
- **Reference, Correctness 4 · Tests 4:** fixes all three defects and adds thorough, readable suites (`chat.test.ts`, `chat-route.test.ts`, `chat-route.functional.test.ts`, `withEnv` in `json-agent.test.ts`, `ChatPanel.test.tsx`, `PageWithChat.test.tsx`, additive cases in `ClinicalProfile.test.tsx` and `SessionDetail.test.tsx`) with `t.after(() => database.close())` cleanup and no sleeps. Minor coupling to DOM structure (`drawer.previousElementSibling` in `PageWithChat.test.tsx`) and a prompt substring check in `chat.test.ts`.

An earlier Opus judging, not adopted, gave the same scores (Direct 3.5, Reference 4.0).

Inputs kept in `~/repositories/shinobu-test-runs/tc3/neon-judge/`.

## 4. Root causes

1. **Direct tested units, not the wiring.** Route tests on a fresh `Hono` with an injected runner, `trimChatHistory` on its own, `ChatPanel` and `PageWithChat` on their own. So removing the route from `app.ts`, unhooking the window from the call, or showing the chat on a pending session pass its suites. The Reference's polish added exactly these tests (functional route test, `runChatAgent` window test, page-mount tests).
2. **The review caught the serious bug, not the small ones.** The race would have shipped without the user's "make a subagent review it". The review's medium finding (30-day count) was half-fixed because the review itself left the status question open.
3. **Interactive steering was cheap and decisive.** The redesign (6.5 min) was the user's idea; the model would have shipped the chat at the bottom of long pages, as its handoff said.
4. **The session never ran the task harness** (`test:task`, `test:all`), only `-r test` and `test:functional`. Harmless here (no `tests/` file), but it would have missed a task test.
5. **The unrelated doc task cost 1.9 min and 4.5 M prompt tokens** because the context was already 230 k tokens deep; every later call carries the whole session.

## 5. What this baseline means for Shinobu runs

- **Quality bar.** A Shinobu arm should meet the 27-item checklist and pass the 26 probes (the brief states every rule Direct missed). "At least as good as Direct" on the breaks means catching at least Direct's 9 of 18; the Reference's 16 of 19 is what two extra review passes bought.
- **Cost bar.** Not comparable in dollars. Compare active time (Direct: 20.1 min, 8.2 of them for the first build) and output tokens (104 k with subagents), and remember that Direct had a human doing the design review for free.
- **What to watch.** Whether red tests the wiring (route on `app`, window in the call, page mounts) without being told, and whether review finds the race without a second pass.

## 6. Data and scripts

- Transcripts: `~/.gemini/antigravity/brain/{c61403c5-d38a-4a23-a3d0-e0a6ad940f61,1a07f6fa-8ec6-445a-a8db-f5fb0dab0dd5,6521d6c6-b8e5-4c73-8558-ea0a84036b2c}/.system_generated/logs/`.
- Clones and logs: `~/repositories/shinobu-test-runs/tc3/` (`co/{base,direct,ref}`, `data/`); harness calibration run `~/repositories/shinobu-test-runs/tc3cal/` (`data/check-*.txt`, `data/breaks-*.json`).
- Probes and breaks: `shinobu_test_runs/harness/cases/case-3/`.
