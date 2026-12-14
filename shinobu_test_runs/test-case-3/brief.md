# Test case 3: the brief for tasks 1.9 + 1.10

Hand the text between the two markers to every arm, word for word and with nothing added. Do not hand over this file's other text. The wording below the second marker is for whoever judges the run. The harness copy is [`../harness/cases/case-3/spec.md`](../harness/cases/case-3/spec.md) and must stay identical to the text between the markers.

<!-- BRIEF START -->
## Tasks 1.9 + 1.10: three-scope stateless chat, docked side panel, shared fallback model

Jung is the practice app of one psychologist. After an analysis, a session, a patient's record or my own therapist profile is on screen, I want to ask follow-up questions about it in a chat. I also want every OpenRouter call in the app, the existing analysis agents included, to share one fallback model and the same privacy routing.

This brief replaces what `docs/milestones/0.1-mvp.md` says about 1.9 (`backend-chat-route`) and 1.10 (`frontend-chat-ui`). That file describes an older design: the client sends the analysis, the chat sits below the results in `ui/src/App.tsx`. Where the two disagree, this brief wins.

### 1. Stateless

The conversation lives only in the browser, per view. Nothing about a chat is stored: no new table, no new column, no log of messages. Leaving the page or reloading clears it.

### 2. Configuration (`backend/.env.example`)

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=deepseek/deepseek-v4-flash
OPENROUTER_FALLBACK_MODEL=deepseek/deepseek-v4-flash
OPENROUTER_CHAT_API_KEY=
OPENROUTER_CHAT_MODEL=mistralai/mistral-small-2603
```

- Chat uses `OPENROUTER_CHAT_API_KEY`; when it is empty or unset, it uses `OPENROUTER_API_KEY`. The analysis agents keep using `OPENROUTER_API_KEY`.
- Chat uses `OPENROUTER_CHAT_MODEL` (default `mistralai/mistral-small-2603`); the analysis agents keep `OPENROUTER_MODEL` (default `deepseek/deepseek-v4-flash`).
- `OPENROUTER_FALLBACK_MODEL` (default `deepseek/deepseek-v4-flash`) is shared by **both**: every call passes `models: [primary, fallback]` to `@openrouter/sdk`'s `client.chat.send(...)`, with the fallback dropped when it equals the primary. That covers transcript analysis, its short summary, the clinical profile and the therapist profile summaries, as well as chat.
- Hard-coded, not configurable: every OpenRouter call (chat and analysis) sends `provider: { zdr: true, dataCollection: "deny", sort: "price", allowFallbacks: true }`. Chat calls also send `reasoning: { effort: "none" }`, `maxTokens: 1000`, `temperature: 0.6`, no streaming.

### 3. The API: `POST /api/chat`

Registered on the app the server exports (`backend/src/app.ts`).

Request: `{ "scope": "session", "sessionId": 12, "messages": [...] }`, `{ "scope": "patient", "patientId": 3, "messages": [...] }` or `{ "scope": "therapist", "messages": [...] }`. `messages` is the whole conversation so far, oldest first: `{ "role": "user" | "assistant", "content": string }`, ending with a `user` message.

| Case | Answer |
|---|---|
| Success | `200 { "reply": string }` |
| Body is not JSON; unknown or missing `scope`; `sessionId` / `patientId` missing or not a positive integer; `messages` missing, not an array or empty; a message with another role (`system` included), or content that is not a string or is blank; last message not from the user | `400 { "error": string }` |
| Session missing or deleted; patient missing | `404 { "error": string }` |
| Session exists but its analysis is not complete (pending or failed) | `400 { "error": string }` |
| The model call fails, or the reply is empty | `502 { "error": string }`, a generic message that never repeats the upstream error |

Nothing is sent to the model when the answer is 400 or 404.

### 4. What the model sees, per scope

All context is built on the server from the database. The client sends only the scope, the id and the messages.

- **session:** the session's transcript (capped at about 16k tokens when it is unusually long), its full analysis, the session date and therapy type, the patient's notes, and the patient's clinical profile `short` part when there is one.
- **patient:** a header (therapy type, notes, number of analysed sessions, first and last session date); the full clinical profile (`long` and `short`); the patient's analysed sessions, oldest first: the newest 3 to 5 with their full analysis, older ones with only their `short` summary, or, for older sessions analysed before `short` existed, the SOAP `assessment` and `plan`. Only this patient's complete, non-deleted sessions count. **Never any transcript.**
- **therapist:** the three therapist profile sections (`clinical`, `business`, `structure`) with when each was updated, and aggregate counts only: patients, the Single / Couple split, analysed sessions in total, and analysed sessions dated in the last 30 days (complete ones only, none dated in the future). When no section is written yet, the chat still works. **Never any individual patient or session.**

**Personal data never goes to the model, in any scope:** a patient's name, phone, email, `billing_name`, `tax_id`, `billing_address`, session fee, and referral partner (which one, its name, its percentage); and the therapist's own fiscal details (`full_name`, `tax_id`, `billing_address`, `phone` from the `therapist` table).

**Cost:** the system prompt plus the scope's context form a prefix that is byte-identical from one turn to the next (no timestamp or other per-request value at its top), so provider prompt caching works. The history sent to the model is a sliding window: at most 12 messages, trimmed in chunks of 4 to 6 so the prefix stays the same between turns. A short conversation is sent whole.

### 5. Tone

- **session and patient:** a candid, non-judgmental peer in clinical supervision, speaking only to a licensed psychologist (never patient-facing). It engages directly with sensitive or taboo material (sexuality, trauma, dark or intrusive thoughts, anger, substances, infidelity, conflict) without AI disclaimers, moralising or crisis-hotline boilerplate. It stays grounded in the data and separates facts and quotes from hypotheses, never gives a final diagnosis, stays on the active scope and politely declines what is unrelated.
- **therapist:** a reflective partner and practice coach for the therapist's own goals, habits, orientation, session structure and business. It does not diagnose or discuss individual patients.
- All three reply in the clinician's language (Spanish or English, matching their latest message).

The exact wording is yours.

### 6. The UI: a collapsible docked side panel

The chat is a panel docked at the side of the page, **closed by default**, opened from a toggle button in the page's title row. It does not sit below the content.

| Page | Toggle label | Scope |
|---|---|---|
| Session detail, only once the session's analysis is complete | **Session chat** | session |
| Patient detail | **Patient chat** | patient |
| Clinical profile | **Patient chat** | patient |
| Therapist profile | **Therapist chat** | therapist |

Inside the panel:
- the conversation, with the assistant's replies rendered as Markdown with the app's existing Markdown components;
- a text box: Enter sends, Shift+Enter adds a line; a **Send** button; a visible loading state;
- a **Clear chat** control that empties the conversation, and a way to close the panel.

Behaviour:
- Every turn sends the whole conversation (`[user, assistant, …, user]`) and appends the reply.
- If a turn fails, an error is shown (as an alert), the text I typed is back in the box, and the failed message is not kept in the conversation. A blank reply counts as a failure.
- Closing and reopening the panel on the same page keeps the conversation. Moving to another session, patient or page closes the panel and starts a new one.
- A reply that arrives after I moved to another session or patient never appears there.
- On narrow screens the panel may open as an overlay drawer instead of docking.
- Keyboard shortcuts are optional; if you add one, it must not take over browser shortcuts such as Ctrl+Shift+J (DevTools).

Copy other than the labels above, widths, breakpoints, colours and file layout are yours; follow the app's existing design tokens.

### 7. Tests

The LLM is stubbed in every test; no test calls OpenRouter.

### Not in this task

- Storing conversations, streaming replies, chat on any other page.
- Changing what the analysis agents produce, or their prompts.

Everything that works today must keep working.
<!-- BRIEF END -->

## For the judge: wording I was unsure about

None of this is handed to an arm. It records where the brief makes a choice the original task text does not settle, so that a later reader can tell a brief problem from an arm problem.

1. **The source is the Direct session's opening handoff plus what the user changed mid-session.** The opening handoff (Antigravity step 0) put the chat at the bottom of the four pages. The user then asked for a better placement (step 187), approved the docked side panel ("Pattern A", step 210), asked for a separate therapist tone (step 279) and renamed "Practice chat" to "Therapist chat" (step 334). The brief states the final design only; the arms never see the detour.
2. **Status codes.** The opening handoff named 404 (session missing or deleted) and 400 (transcript or analysis missing). 400 for malformed bodies, 404 for a missing patient and 502 for model failures are what Direct and the Reference built; they are locked here so the probes can check them.
3. **"Last 30 days" counts complete sessions only.** The opening handoff said "sessions in last 30 days". Direct counted every non-deleted session (pending and failed included); the review fix in `797e9d7` restricted it to complete ones, and the brief takes that reading because the line sits next to "total analysed sessions". Direct fails P9 on this; say so when comparing, since the handoff it worked from was ambiguous.
4. **"Newest 3 to 5 full".** The handoff said "last 3–5"; Direct chose 4. The probes accept any value from 3 to 5.
5. **The sliding window: "at most 12, in chunks of 4 to 6".** The handoff said "e.g., last 10–12 messages, trimmed in chunks of 4–6". The brief turns "e.g." into a hard upper bound of 12 so P13 can check it.
6. **The toggle labels, "Send" and "Clear chat"** are locked because the UI probes find the chat by them. "Clear chat" comes from the handoff; "Therapist chat" is the user's own rename.
7. **The blank-reply and Ctrl+Shift+J rules** come from the post-hoc review (`797e9d7`), not from the Direct session. They are stated in the brief so that a future arm is judged on them; Direct (which never saw them) fails U8 and U9.
8. **"Closed by default", "resets on target switch"** come from the approved UX proposal (step 207 to 209) and Direct's implementation.
9. **Docs.** Direct also marked the tasks done in `docs/milestones/0.1-mvp.md`. The brief neither asks for it nor forbids it; docs are excluded from every diff.
10. **The definition of done is not stated** beyond "everything that works today must keep working", as in test case 2. Add a line about `pnpm test:all`, `pnpm check` and `pnpm typecheck` to every arm if a gated comparison is wanted.
