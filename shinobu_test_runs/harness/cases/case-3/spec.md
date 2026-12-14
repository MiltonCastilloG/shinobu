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
