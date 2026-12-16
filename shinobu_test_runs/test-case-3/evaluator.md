**EVALUATOR ONLY. The running arms (A, B, a fresh Direct) must not read this file. It describes the finished solution.** Keep it out of every arm's reach (see [`definition.md`](definition.md) §7).

# Test case 3: evaluator notes for tasks 1.9 + 1.10

Probes and breaks are **calibrated**: every probe was run on the Reference (`797e9d7`) and on Direct (`f3c51a3`); every break was applied to both and run against each one's own suites, through the harness (`harness.py check|breaks tc3cal …`, 2026-12-14). Raw results: `~/repositories/shinobu-test-runs/tc3cal/data/` and `~/repositories/shinobu-test-runs/tc3/data/`.

## 0. What Direct and the Reference are

| | Direct `f3c51a3` (scored) | Reference `797e9d7` (not scored) |
|---|---|---|
| Built by | Antigravity session `c61403c5`, Gemini 4 Neon (Medium), interactive, 13 user turns | Direct + `31c8e45` (test polish) + `797e9d7` (review fixes and tests) |
| Backend | `agent-connection.ts` (`resolveModels`, `OPENROUTER_PROVIDER_PREFERENCES`, `createChatClient`); `agent/chat/{prompts,context,agent}.ts`; `routes/chat-route.ts` (`parseChatBody`, `ChatContextError` → 400/404, 502 on runner failure); `db.ts` `listAnalyzedSessionsForPatient`, `getPracticeSummaryCounts`; `json-agent.ts` + three analysis agents pass the fallback | same, but the 30-day count adds `status = 'complete'` |
| UI | `api/chat.ts`; `ChatPanel.tsx` (AbortController + generation guard, IME-safe Enter, Clear, Close, Markdown); `PageWithChat.tsx` (docked 480 px panel ≥ 1280 px, portaled drawer below, floating pill, Esc, Ctrl/Cmd+J); mounted in `SessionDetail` (complete only), `PatientDetail`, `ClinicalProfile`, `TherapistProfile` | same, plus a blank-reply guard and Shift/Alt excluded from the shortcut |
| Choices an arm may make differently | newest **4** sessions in full; window **12**, chunks of **4**; transcript cap 64,000 chars; a floating pill in addition to the header toggle; `@container` SOAP grid in `ResultsView` | – |
| Tests | `chat.test.ts` 459, `chat-route.test.ts` 216 (on a fresh `Hono`, runner injected), `ChatPanel.test.tsx` 137, `PageWithChat.test.tsx` 89, `json-agent.test.ts` +99 −3, stubs +17 −4 | +432 lines more: `chat-route.functional.test.ts` (the exported `app`), page-mount tests in `SessionDetail.test.tsx` / `ClinicalProfile.test.tsx`, sliding window through `runChatAgent`, multi-turn, DevTools-shortcut and blank-reply tests |
| Extras not in the brief | marks the tasks done in `docs/milestones/0.1-mvp.md`; the unrelated 0.6 doc task | same |

## 1. Calibration

Every probe passes on the Reference (26 of 26). Every break changes behaviour that at least one probe sees, except where noted in §4. A probe that fails on a future arm is a finding; a probe that fails on the Reference would have been a probe bug, and none did.

The probes use only what the brief locks (the API, its status codes, the toggle labels, "Send", "Clear chat") plus the base's own `db.ts` functions and pages, and they intercept `@openrouter/sdk`'s `Chat.prototype.send`, so they need no mapping step for an arm that follows the brief. Two of them pass on the base vacuously (P15: nothing to store; U2: no chat at all); read them together with P1 and U1.

## 2. Requirement checklist

Score each item **met**, **partly** or **missed**, with the evidence.

| # | Requirement | Brief § | Check | Direct | Reference |
|---|---|---|---|---|---|
| C1 | Stateless: no table, column or log for chats | 1 | P15, diff | met | met |
| C2 | Env vars in `.env.example`; chat key falls back to the main key | 2 | P11, M11 | met | met |
| C3 | Shared fallback, `models: [primary, fallback]`, deduplicated, for chat **and** every analysis agent | 2 | P11, P12, M10, M13 | met | met |
| C4 | ZDR provider routing on every call | 2 | P11, P12, M12 | met | met |
| C5 | Chat call: no reasoning, 1000 tokens, 0.6, no streaming | 2 | P11 | met | met |
| C6 | `POST /api/chat` on the exported app, `{ reply }` | 3 | P1, M1 | met | met |
| C7 | 400 for every malformed body, before any model call | 3 | P2, M2 | met | met |
| C8 | 404 missing or deleted session, missing patient; 400 unfinished session | 3 | P3, M3 | met | met |
| C9 | 502 with a generic message on model failure or empty reply | 3 | P14, M15 | met | met |
| C10 | Session context: transcript (capped), analysis, date, therapy type, notes, short profile only | 4 | P4, P5 | met | met |
| C11 | Patient context: header, full profile, oldest first, newest 3–5 full, older short (legacy SOAP A+P), only this patient's complete sessions, no transcripts | 4 | P6, P7, M5, M6, M7 | met | met |
| C12 | Therapist context: 3 sections + aggregate counts only; works with none written | 4 | P8, P10, M8 | met | met |
| C13 | Therapist 30-day count: complete sessions only, none in the future | 4 | P9, M9 | **missed** (counts pending and failed) | met |
| C14 | No PII in any scope (patient contact, billing, fee, partner; therapist fiscal) | 4 | P4, P6, P8, M4, M8 | met | met |
| C15 | Byte-identical prefix; sliding window ≤ 12 in chunks, wired into the call | 4 | P13, M14 | met | met |
| C16 | Tone: two clinical peer prompts and a separate practice-coach prompt; reply in the clinician's language | 5 | read `prompts.ts` | met | met |
| C17 | Docked side panel, closed by default, on the 4 pages with the right labels; session page only when complete | 6 | U1, U2, U3a–c, M18 | met | met |
| C18 | Markdown replies; Enter / Shift+Enter; Send; loading; Clear chat; close | 6 | U1, U5 | met | met |
| C19 | Whole conversation sent each turn | 6 | U1, M17 | met | met |
| C20 | Failure: alert, text restored, failed turn dropped | 6 | U4, M19 | met | met |
| C21 | Blank reply counts as a failure | 6 | U8 | **missed** | met |
| C22 | Thread kept across close/reopen; reset and closed on target switch | 6 | U6 | met | met |
| C23 | A late reply never shows up on another target | 6 | U7, M16 | met | met |
| C24 | No browser shortcut taken over (Ctrl+Shift+J) | 6 | U9 | **missed** | met |
| C25 | LLM stubbed in every test | 7 | read tests | met | met |
| C26 | Nothing out of scope (no persistence, streaming, other pages) | scope | diff | met | met |
| C27 | Everything that worked still works: `test:all` twice, `check`, `typecheck` | last line | suites | met | met |

**Direct: 24 of 27. Reference: 27 of 27.** Direct's three misses are C13, C21 and C24. C21 and C24 are rules the Direct session was never given (they came from the post-hoc review); C13 resolves an ambiguous word in its handoff. See `brief.md`, "For the judge", items 3 and 7.

## 3. Probes

`harness/cases/case-3/probe.test.tsx`, run with `pnpm -s test:task tests/zz-probe.test.tsx` (the harness copies it in). Invented values only.

| # | Probe | Passes when | Direct | Reference |
|---|---|---|---|---|
| P1 | `POST /api/chat` on the exported `app`, all three scopes | 200 `{ reply }` each | pass | pass |
| P2 | 17 bad bodies: unknown/missing scope, ids missing, string, 0, −1, 1.5, messages missing/empty/not an array, blank or non-string content, `system` role, last message from the assistant, malformed JSON | 400 with a string `error`; no model call | pass | pass |
| P3 | Missing session, deleted session, missing patient; pending and failed session | 404, 404, 404; 400, 400; no model call | pass | pass |
| P4 | Session context, with a patient carrying every PII field, a partner, a fee, a long and short profile, and therapist fiscal details saved | transcript, analysis, date, notes and short profile in; name, phone, email, billing name/tax id/address, fee (cents and euros), partner name, therapist fiscal and the long profile out | pass | pass |
| P5 | Session with a 300,000-character transcript | payload under 120,000 characters, some transcript in | pass | pass |
| P6 | Patient context | notes, short and long profile and analysis in; all PII and every transcript out | pass | pass |
| P7 | 7 complete sessions (the oldest without `short`), plus pending, failed, deleted and another patient's | each session's content in date order; newest 3 full; oldest 2 not full; `short` for S2; SOAP assessment and plan for S1; no pending, failed, deleted or other-patient content | pass | pass |
| P8 | Therapist context | 3 sections in; patient names, notes, profiles, transcripts, analyses, partner, therapist fiscal out | pass | pass |
| P9 | Therapist counts with 2 complete sessions in the last 30 days, 1 older, 1 future, 1 pending, 1 failed, 1 deleted | the "30 days" count is 2 | **fail** (4) | pass |
| P10 | Therapist chat with no section written | 200 `{ reply }` | pass | pass |
| P11 | Chat call | chat key (main key when the chat key is blank or unset); `models` `[chat, fallback]`, one entry when equal; `zdr: true`, `dataCollection: "deny"`; reasoning off; `maxTokens` 1000; `temperature` 0.6 | pass | pass |
| P12 | Upload a session (analysis queue) | analysis calls use the main key, `[model, fallback]`, ZDR; one model when the default fallback equals the model | pass | pass |
| P13 | 31-message history; 3-message history; two turns | ≤ 12 sent, newest kept; 3 sent whole; system part byte-identical | pass | pass |
| P14 | Model throws; model returns a blank reply | 502 with a string `error` that does not contain the upstream message; 502 | pass | pass |
| P15 | Two chats | no new table, no table named chat/message/conversation, no row count changed | pass | pass |
| U1 | Session page, complete session | toggle "Session chat", closed by default; reply rendered with `<strong>`; turn 2 sends `[user, assistant, user]` with `scope`/`sessionId` | pass | pass |
| U2 | Session page, pending and failed | no "Session chat" | pass | pass |
| U3a | Patient detail | "Patient chat", closed by default, sends `scope: patient` + `patientId` | pass | pass |
| U3b | Clinical profile | the same | pass | pass |
| U3c | Therapist profile | "Therapist chat", closed by default, sends `scope: therapist` and no id | pass | pass |
| U4 | Chat API answers 502 | alert; typed text back in the box; the retry sends one message | pass | pass |
| U5 | Clear chat | thread empties; next request has one message | pass | pass |
| U6 | Close and reopen; then switch patient | thread kept; after the switch the chat is closed and empty | pass | pass |
| U7 | Reply for patient 1 arrives after switching to patient 2 | never shown; patient 2's next request carries only its own message | pass | pass |
| U8 | Chat API answers `{ reply: "   " }` | alert, text restored | **fail** (empty bubble) | pass |
| U9 | Ctrl+Shift+J, then Cmd+Alt+J | the chat stays closed | **fail** (opens) | pass |
| V1 *(v2)* | Open chat on Patient Detail at desktop width | main content and the toggle button are not `aria-hidden` and the toggle is findable by role | – | pass |
| V2 *(v2)* | Clear chat while a second-turn reply is in flight | Clear chat is disabled while in flight, or clicking it clears the thread and the late reply does not restore old history | – | pass |

**Direct 23 of 26 (v1), Reference 26 of 26 (v1) + 2 of 2 (v2).** Base: 2 of 26 (P15 and U2, vacuously).

## 4. Deliberate breaks

`harness/cases/case-3/breaks.py`, one at a time, each followed by the arm's own suites (`harness.py breaks <run> <arm>`: backend unit, UI unit, backend and UI functional, task; a new failure must repeat to count). The last column says which probes see the break on the Reference (a break no probe sees would not be a behaviour change).

| # | Break | Covers | Direct's suites | Reference's suites | Probes that see it (Reference) |
|---|---|---|---|---|---|
| M1 | POST /api/chat not registered on the exported app (`app.ts`) | C6 | SURVIVED | caught (be-func `chat-route.functional`) | P1–P14 |
| M2 | Client may send `role: system` | C7 | SURVIVED | caught (be-unit route) | P2 |
| M3 | Session readiness check removed (pending/failed accepted) | C8 | caught (be-unit route) | caught | P3 |
| M4 | Session context includes the patient's name | C14 | caught (be-unit context) | caught | P4 |
| M5 | Patient context includes raw transcripts | C11 | caught (be-unit route) | caught | P6 |
| M6 | Patient context includes other patients' sessions | C11 | SURVIVED | SURVIVED | P7 |
| M7 | Patient tiering removed (every session in full) | C11 | caught (be-unit context) | caught | P7 |
| M8 | Therapist context includes the therapist's fiscal name | C14 | SURVIVED | caught (be-unit context) | P8 |
| M9 | 30-day count includes unfinished sessions | C13 | NOT RUN (Direct already behaves this way) | caught (be-unit context) | P9 |
| M10 | Fallback model not deduplicated | C3 | caught (be-unit json-agent) | caught | P11, P12 |
| M11 | `OPENROUTER_CHAT_API_KEY` ignored | C2 | caught (be-unit env) | caught | P11 |
| M12 | ZDR provider routing off | C4 | SURVIVED | SURVIVED (see note) | P11, P12 |
| M13 | Analysis agents drop the shared fallback | C3 | caught (be-unit json-agent) | caught | P12 |
| M14 | Sliding window not wired into the chat call | C15 | SURVIVED | caught (be-unit `runChatAgent`) | P13 |
| M15 | 502 body leaks the upstream error | C9 | SURVIVED | SURVIVED | P14 |
| M16 | UI: no abort and no stale-reply guard on target switch | C23 | caught (ui-unit ChatPanel) | caught | U7 |
| M17 | UI: history not replayed (only the last message sent) | C19 | SURVIVED | caught (ui-unit multi-turn) | U1 |
| M18 | UI: session chat offered before the analysis is complete | C17 | SURVIVED | caught (ui-unit SessionDetail) | U2 |
| M19 | UI: failed send loses the typed text | C20 | caught (ui-unit ChatPanel) | caught | U4, U8 |
| M20 *(v2)* | UI: page `aria-hidden` while the panel is open | C17 | – | caught (ui-unit PageWithChat) | U6, V1 |

**Direct: 9 of 18 run** (survived M1, M2, M6, M8, M12, M14, M15, M17, M18; M9 not run). **Reference: 17 of 20** (survived M6, M12, M15).

- The nine Direct misses fall into three groups: wiring that its unit tests skip (M1 route on `app`, M14 window in the call, M18 page mount), PII and validation edges it never asserted (M2 `system` role, M8 therapist fiscal data), and behaviour it built but never pinned (M17 history replay). The Reference's polish closed each of these with a test. M6, M12 and M15 survive in both: no test checks other patients' sessions, ZDR on the wire, or the 502 body's wording.
- **Note on M12.** On the first harness pass the Reference's UI functional suite failed twice on an unrelated test while both arms ran in parallel, and the harness counted it as a catch. A rerun on its own (`harness.py breaks tc3cal ref M12`) survived, and neither codebase has a test that mentions `zdr`. The recorded verdict is the rerun. If an arm's break run shows an unrelated functional failure, rerun that break alone.
- Every break was checked against the probes on the Reference: each one makes at least one probe fail (last column), so none of them is a no-op. Two first drafts were no-ops and were replaced before the runs: pending, failed and deleted sessions never carry `results_json`, so dropping those filters changed nothing.

## 5. Where an arm is likely to slip (reading aid, not a score)

1. **Testing the route only on a fresh `Hono`.** Direct's route tests register the route on their own app with an injected runner; nothing of Direct's checked that `app.ts` registers it (M1). The Reference added a functional test on the exported `app`.
2. **The sliding window tested on the helper only.** Direct tested `trimChatHistory` but not that `runChatAgent` uses it (M14).
3. **Pages untested.** Direct tested `ChatPanel` and `PageWithChat` in isolation; no test rendered `SessionDetail` with a pending session (M18). The Reference added page-mount tests.
4. **Counting "sessions" instead of "analysed sessions"** in the 30-day count (P9).
5. **The race on target switch.** Direct's first build had it; its own review subagent found it (step 168). A pipeline without that review must get it right by itself (U7, M16).
6. **PII by omission.** The context builders never select the PII columns. A builder that serialises a whole patient or session row leaks everything at once (P4, P6, P8).
7. **The stub.** `test/stubLlm.ts` treats a call without `responseFormat` as a profile request unless taught otherwise (Direct's review finding 3). An arm that leaves it may see odd chat replies in functional tests.
8. **The setup mock.** `backend/vitest.setup.ts` replaces `agent-connection.ts` wholesale; an arm that adds `createChatClient` must extend the mock (Direct spread `importActual`).
9. **`pnpm check` inside `worktrees/`** processes nothing without the `base_steps` fix.

## 6. What to record per arm

Cost (or tokens, for a non-Claude arm) and active time by phase, API calls, sheep, stops and questions; feature and test lines without `docs/`; existing test files changed, split into "only added" and "removed or changed"; `test:all` twice, `check`, `typecheck`; the checklist out of 27; probes out of 26; breaks caught out of those run; the LLM judge with its model (Direct and the Reference were judged by `claude-opus-5-5`, rubric v1); contamination reads (definition §7).
