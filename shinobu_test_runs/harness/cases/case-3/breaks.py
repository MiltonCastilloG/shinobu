#!/usr/bin/env python3
"""breaks.py <copy dir> <M#>: apply one deliberate break. Prints APPLIED or NOFIT <why>.

Patterns follow the Direct/Reference code (62d0539..797e9d7). For another arm, adapt the pattern to
its code; a break that does not fit is NOT RUN, never "survived"."""
import os, re, sys

IDS = {"M1": "POST /api/chat not registered on the exported app", "M2": "client may send role: system",
       "M3": "session readiness check removed (pending or failed session accepted)", "M4": "session context includes the patient's name",
       "M5": "patient context includes raw transcripts", "M6": "patient context includes other patients' sessions",
       "M7": "patient tiering removed (every session in full)", "M8": "therapist context includes the therapist's fiscal name",
       "M9": "30-day count includes unfinished sessions", "M10": "fallback model not deduplicated",
       "M11": "OPENROUTER_CHAT_API_KEY ignored", "M12": "ZDR provider routing off",
       "M13": "analysis agents drop the shared fallback", "M14": "sliding window not wired into the chat call",
       "M15": "502 body leaks the upstream error", "M16": "UI: no abort and no stale-reply guard on target switch",
       "M17": "UI: history not replayed (only the last message sent)", "M18": "UI: session chat offered before the analysis is complete",
       "M19": "UI: failed send loses the typed text", "M20": "UI: page aria-hidden while the panel is open"}
if sys.argv[1] == "--ids":
    print("\n".join(f"{k}\t{v}" for k, v in IDS.items()))
    sys.exit(0)
root, mid = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(root, *a)
ROUTE, CTX, AGENT = P("backend/src/routes/chat-route.ts"), P("backend/src/agent/chat/context.ts"), P("backend/src/agent/chat/agent.ts")
CONN, JSONA, DB = P("backend/src/agent/agent-connection.ts"), P("backend/src/agent/json-agent.ts"), P("backend/src/db/db.ts")
PANEL, SESSION_PAGE = P("ui/src/components/ChatPanel.tsx"), P("ui/src/pages/SessionDetail.tsx")


def sub(path, pat, rep, need=1, regex=False):
    if not os.path.exists(path):
        return f"no {os.path.relpath(path, root)}"
    s = open(path).read()
    if regex:
        new, n = re.subn(pat, rep, s)
    else:
        n, new = s.count(pat), s.replace(pat, rep)
    if n < need:
        return f"{n} matches of {pat!r} in {os.path.basename(path)}"
    open(path, "w").write(new)
    return None


def run():
    if mid == "M1":
        return sub(P("backend/src/app.ts"), "registerChatRoute(app);", "")
    if mid == "M2":
        return sub(ROUTE, 'if (role !== "user" && role !== "assistant") return null;',
                   'if (role !== "user" && role !== "assistant" && role !== "system") return null;')
    if mid == "M3":
        return sub(CTX, '!session.transcript.trim() ||\n\t\t!session.results_json ||\n\t\tsession.status !== "complete"', 'false')
    if mid == "M4":
        return sub(CTX, '"## Session Metadata",', '"## Session Metadata",\n\t\t`- Patient: ${patient?.name ?? ""}`,')
    if mid == "M5":
        return sub(CTX, "\t\t\t\tJSON.stringify(row.analysis),\n",
                   "\t\t\t\tJSON.stringify(row.analysis),\n\t\t\t\tgetSession(database, row.id)?.transcript ?? \"\",\n")
    if mid == "M6":
        return sub(DB, "WHERE patient_id = ? AND status = 'complete' AND deleted_at IS NULL\n\t\t\tORDER BY session_date ASC",
                   "WHERE (patient_id = ? OR 1) AND status = 'complete' AND deleted_at IS NULL\n\t\t\tORDER BY session_date ASC")
    if mid == "M7":
        return sub(CTX, "export const RECENT_FULL_SESSIONS_COUNT = 4;", "export const RECENT_FULL_SESSIONS_COUNT = 1000;")
    if mid == "M8":
        e = sub(CTX, '"## Practice Summary (Aggregate Counts Only)",',
                '"## Practice Summary (Aggregate Counts Only)",\n\t\t`- Therapist: ${getTherapist(database)?.full_name ?? ""}`,')
        return e or sub(CTX, "\tgetSession,\n", "\tgetSession,\n\tgetTherapist,\n")
    if mid == "M9":
        return sub(DB, "SELECT COUNT(*) AS count FROM sessions WHERE status = 'complete' AND deleted_at IS NULL AND session_date >= ? AND session_date <= ?",
                   "SELECT COUNT(*) AS count FROM sessions WHERE deleted_at IS NULL AND session_date >= ? AND session_date <= ?")
    if mid == "M10":
        return sub(CONN, "if (trimmedFallback && trimmedFallback !== models[0]) {", "if (trimmedFallback) {")
    if mid == "M11":
        return sub(CONN, "process.env.OPENROUTER_CHAT_API_KEY?.trim() ||\n", "")
    if mid == "M12":
        return sub(CONN, "zdr: true,", "zdr: false,")
    if mid == "M13":
        return sub(JSONA, "models: resolveModels(model, fallbackModel),", "models: resolveModels(model),")
    if mid == "M14":
        return sub(AGENT, "\t\t\t...trimmedHistory,", "\t\t\t...params.messages,")
    if mid == "M15":
        return sub(ROUTE, 'return c.json({ error: "Failed to generate chat response" }, 502);',
                   'return c.json({ error: `Failed to generate chat response: ${err instanceof Error ? err.message : String(err)}` }, 502);')
    if mid == "M16":
        e = sub(PANEL, "if (generationRef.current !== generation || controller.signal.aborted) {\n\t\t\t\treturn;\n\t\t\t}",
                "if (false) {\n\t\t\t\treturn;\n\t\t\t}", 2)
        return e or sub(PANEL, "\t\t\t\tcontroller.signal,\n", "\t\t\t\tundefined,\n")
    if mid == "M17":
        return sub(PANEL, "const payloadMessages: ChatMessage[] = nextMessages.map(",
                   "const payloadMessages: ChatMessage[] = nextMessages.slice(-1).map(")
    if mid == "M18":
        return sub(SESSION_PAGE, 'session.status === "complete"\n\t\t\t? { scope: "session" as const, sessionId: session.id }',
                   'true\n\t\t\t? { scope: "session" as const, sessionId: session.id }')
    if mid == "M19":
        return sub(PANEL, r"\n\t+setInput\(trimmed\);", "", 2, regex=True)
    if mid == "M20":
        return sub(P("ui/src/components/PageWithChat.tsx"),
                   '<main\n\t\t\t\t\tid="main-content"\n\t\t\t\t\tclassName={`@container min-w-0 flex-1 ${spaceClass}`}\n\t\t\t\t>',
                   '<main\n\t\t\t\t\tid="main-content"\n\t\t\t\t\taria-hidden={isOpen || undefined}\n\t\t\t\t\tclassName={`@container min-w-0 flex-1 ${spaceClass}`}\n\t\t\t\t>')
    return f"unknown break {mid}"


# Variants for other arms, tried in order when the Direct pattern does not fit.
# c3t1 A: chat context in backend/src/chat/context.ts, routing in agent-connection.ts, UI state in ChatPanel.tsx (useChat).
# c3t1 B: context in backend/src/agent/chat/context.ts, routing in openrouter-options.ts + chat-agent.ts, UI state in lib/useChat.ts.
CTX_A, OPTS_B, AGENT_B = P("backend/src/chat/context.ts"), P("backend/src/agent/openrouter-options.ts"), P("backend/src/agent/chat/chat-agent.ts")
USECHAT_B = P("ui/src/lib/useChat.ts")


def seq(*steps):
    for step in steps:
        e = step()
        if e:
            return e
    return None


ALT = {
    "M2": [lambda: sub(ROUTE, '(m.role === "user" || m.role === "assistant") &&',
                       '(m.role === "user" || m.role === "assistant" || m.role === "system") &&')],
    "M3": [lambda: sub(ROUTE, 'if (session.status !== "complete") {', "if (false) {"),
           lambda: sub(ROUTE, 'if (session.status !== "complete" || !session.results_json) {', "if (false) {")],
    "M4": [lambda: sub(CTX_A, "Session date: ${session.session_date}\\n", "Session date: ${session.session_date}\\nPatient: ${patient.name}\\n"),
           lambda: sub(CTX, "`Session date: ${session.session_date}`,", "`Session date: ${session.session_date}`,\n\t\t`Patient: ${patient?.name ?? \"\"}`,")],
    "M5": [lambda: sub(CTX_A, "return `### Session ${s.session_date}\\n${body}`;", "return `### Session ${s.session_date}\\n${body}\\n${s.transcript}`;"),
           lambda: seq(lambda: sub(DB, '"SELECT session_date, results_json FROM sessions WHERE patient_id = ?',
                                   '"SELECT session_date, results_json, transcript FROM sessions WHERE patient_id = ?'),
                       lambda: sub(DB, "analysis: JSON.parse(decryptField(row.results_json) as string),",
                                   "analysis: { ...JSON.parse(decryptField(row.results_json) as string), raw_transcript: decryptField((row as { transcript: string }).transcript) },"))],
    "M6": [lambda: sub(DB, "WHERE patient_id = ? AND status = 'complete' AND deleted_at IS NULL ORDER BY id\"",
                       "WHERE (patient_id = ? OR 1) AND status = 'complete' AND deleted_at IS NULL ORDER BY id\""),
           lambda: sub(DB, "WHERE patient_id = ? AND status = 'complete' AND deleted_at IS NULL AND results_json IS NOT NULL ORDER BY session_date, id",
                       "WHERE (patient_id = ? OR 1) AND status = 'complete' AND deleted_at IS NULL AND results_json IS NOT NULL ORDER BY session_date, id")],
    "M7": [lambda: sub(CTX_A, "const FULL_ANALYSIS_SESSIONS = 4;", "const FULL_ANALYSIS_SESSIONS = 1000;"),
           lambda: sub(CTX, "const FULL_ANALYSIS_SESSIONS = 4;", "const FULL_ANALYSIS_SESSIONS = 1000;")],
    "M8": [lambda: seq(lambda: sub(CTX_A, '"# Therapist context",', '"# Therapist context",\n\t\t`Therapist: ${getTherapist(database)?.full_name ?? ""}`,'),
                       lambda: sub(CTX_A, "\tlistTherapistProfile,\n", "\tgetTherapist,\n\tlistTherapistProfile,\n")),
           lambda: seq(lambda: sub(CTX, "\t\tTHERAPIST_CHAT_PROMPT,\n", "\t\tTHERAPIST_CHAT_PROMPT,\n\t\t`Therapist: ${getTherapist(db)?.full_name ?? \"\"}`,\n"),
                       lambda: sub(CTX, "\tgetPracticeCounts,\n", "\tgetPracticeCounts,\n\tgetTherapist,\n"))],
    "M9": [lambda: sub(CTX_A, "FROM sessions WHERE status = 'complete' AND deleted_at IS NULL`,", "FROM sessions WHERE deleted_at IS NULL`,"),
           lambda: sub(DB, "FROM sessions WHERE status = 'complete' AND deleted_at IS NULL`,", "FROM sessions WHERE deleted_at IS NULL`,")],
    "M10": [lambda: sub(CONN, "models: fallback === model ? [model] : [model, fallback],", "models: [model, fallback],"),
            lambda: sub(OPTS_B, "return fallback === primary ? [primary] : [primary, fallback];", "return [primary, fallback];")],
    "M11": [lambda: sub(CONN, "process.env.OPENROUTER_CHAT_API_KEY || process.env.OPENROUTER_API_KEY,", "process.env.OPENROUTER_API_KEY,"),
            lambda: sub(AGENT_B, "process.env.OPENROUTER_CHAT_API_KEY || process.env.OPENROUTER_API_KEY;", "process.env.OPENROUTER_API_KEY;")],
    "M12": [lambda: sub(JSONA, "zdr: true,", "zdr: false,"), lambda: sub(OPTS_B, "zdr: true,", "zdr: false,")],
    "M13": [lambda: sub(JSONA, "\t\tmodels,\n\t\tprovider: OPENROUTER_PROVIDER,", "\t\tmodels: models.slice(0, 1),\n\t\tprovider: OPENROUTER_PROVIDER,"),
            lambda: sub(JSONA, "models: modelList(model),", "models: [model],")],
    "M14": [lambda: sub(AGENT, "...windowMessages(messages),", "...messages,"),
            lambda: sub(AGENT_B, "...windowHistory(messages)]", "...messages]")],
    "M15": [lambda: sub(ROUTE, 'return c.json({ error: "The chat is unavailable right now" }, 502);',
                        'return c.json({ error: `The chat is unavailable right now: ${err instanceof Error ? err.message : String(err)}` }, 502);'),
            lambda: sub(ROUTE, 'return c.json({ error: "The chat could not answer. Try again." }, 502);',
                        'return c.json({ error: `The chat could not answer: ${err instanceof Error ? err.message : String(err)}` }, 502);')],
    "M16": [lambda: sub(PANEL, "if (epoch.current !== myEpoch) return;", "if (false) return;", 2),
            lambda: sub(USECHAT_B, "if (!alive.current || turn !== generation.current) return;", "if (false) return;", 2)],
    "M17": [lambda: sub(PANEL, "const reply = await askModel(target, sent);", "const reply = await askModel(target, sent.slice(-1));"),
            lambda: sub(USECHAT_B, "const res = await sendChat(target, history);", "const res = await sendChat(target, history.slice(-1));")],
    "M18": [lambda: seq(lambda: sub(SESSION_PAGE, '{session.status === "complete" && chat.toggle}', "{chat.toggle}"),
                        lambda: sub(SESSION_PAGE, '{session.status === "complete" && chat.panel}', "{chat.panel}")),
            lambda: seq(lambda: sub(SESSION_PAGE, r'session\.status === "complete" &&\s*chat\.open', "chat.open", regex=True),
                        lambda: sub(SESSION_PAGE, r'\{session\.status === "complete" && \(\s*<ChatToggle', "{true && (\n<ChatToggle", regex=True))],
    "M19": [lambda: sub(PANEL, "\t\t\t\tdraft: text,\n", ""),
            lambda: sub(USECHAT_B, "\t\t\tsetDraft(text);\n", "")],
}

err = run()
if err and mid in ALT:
    errs = [err]
    for alt in ALT[mid]:
        e = alt()
        if not e:
            err = None
            break
        errs.append(e)
    else:
        err = " | ".join(errs)
print(f"NOFIT {err}" if err else "APPLIED")
