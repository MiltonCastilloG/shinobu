#!/usr/bin/env python3
"""Case 1 (jung 2.12 analysis-queue) deliberate breaks.

breaks.py <copy dir> <id>  -> prints APPLIED or NOFIT <why>
breaks.py --ids            -> prints the break ids

Each break has one or more variants (TR4's and TR6's code shapes). A variant is a list of
(regex, replacement[, path substring]) edits; each regex must match exactly once across all non-test
source files under backend/src and ui/src (or only those whose path contains the substring). The first variant whose edits all fit is applied. A break that fits
no variant is NOFIT: adapt it by hand or add a variant, never count it as survived.
"""
import glob, os, re, sys

WAIT = (r'enqueueAnalysis\((?:\w+, )?created\.session\.id\);',
        lambda m: m.group(0) + ' while ((db.prepare("SELECT status FROM sessions WHERE id = ?").get(created.session.id) as { status: string } | undefined)?.status === "pending") await new Promise((r) => setTimeout(r, 5));')
START_CHECK = r'session\??\.status !== "pending" \|\|\s+session\.patient_id === null \|\|\s+!session\.therapy_type'

START_A5 = r'\t\tsession\.deleted_at !== null \|\|\n\t\tsession\.patient_id === null \|\|\n\t\tsession\.status !== "pending" \|\|\n\t\tsession\.therapy_type === null'
START_B5 = r'session\.patient_id !== null &&\n\t\t\t\t\tsession\.status === "pending"'
START_T11 = r'session\?\.status !== "pending" \|\|\n\t\tsession\.patient_id === null \|\|\n\t\tsession\.therapy_type === null'
RETRY_409_T11 = r'\n\t+if \(session\.{0}\) \{{\n\t+return c\.json\(\{{ error: "{1}" \}}, 409\);\n\t+\}}'

# Variants come from earlier runs' code: TR4/TR6 B first, then TR5 A and TR5 B. Add one when a new run's code fits none.
BREAKS = {
    "M1": ("queue runs in parallel", [
        [(r'draining \?\?= drain\(\);', 'draining = drain();')],
        [(r'if \(draining\) return;', '')],
        [(r'if \(working\) return;', '')],
        [(r'worker \?\?= drain\(\);', 'worker = drain();', "analysis-queue")],  # TR11 B
    ]),
    "M2": ("a session analysed twice", [
        [(r'if \(active\.has\(sessionId\)\) return "already_queued";', ''), (START_CHECK, '!session?.therapy_type')],
        [(r'if \(!active\.has\(sessionId\)\)', 'if (true as boolean)'), (START_CHECK, '!session?.therapy_type')],
        [(r'if \(active\.has\(sessionId\)\) return \{ ok: true \};', ''), (START_A5, '\t\tsession.therapy_type === null')],
        [(r'if \(isKnown\(database, id\)\) return \{ ok: true \};', ''), (START_B5, 'true')],
        [(r'if \(active\.has\(sessionId\)\) return \{ ok: true, queued: false \};', '', "analysis-queue"), (r'\t\tsession\.patient_id === null \|\|\n\t\tsession\.status !== "pending" \|\|\n', '', "analysis-queue")],
        [(r'if \(queued\.has\(sessionId\)\) return true;', '', "analysis-queue"), (START_T11, '!session ||\n\t\tsession.therapy_type === null', "analysis-queue")],  # TR11 B
    ]),
    "M3": ("no re-check when a job starts", [
        [(START_CHECK, '!session?.therapy_type')],
        [(START_A5, '\t\tsession.therapy_type === null')],
        [(START_B5, 'true')],
        [(r'\t\tsession\.patient_id === null \|\|\n\t\tsession\.status !== "pending" \|\|\n', '', "analysis-queue")],
        [(START_T11, '!session ||\n\t\tsession.therapy_type === null', "analysis-queue")],  # TR11 B
    ]),
    "M4": ("a session without a patient accepted", [
        [(r'session\.patient_id === null \|\|\n\t\tsession\.status !== "pending"\n', 'session.status !== "pending"\n')],
        [(r'if \(!session \|\| session\.patient_id === null \|\| session\.status !== "pending"\)', 'if (!session || session.status !== "pending")')],
        [(r'!session \|\| session\.patient_id === null \|\| session\.status', '!session || session.status')],
        [(r'if \(session\.patient_id === null\) return \{ ok: false, reason: "no_patient" \};', '', "analysis-queue")],
        [(r'if \(!session \|\| session\.patient_id === null\) return false;', 'if (!session) return false;', "analysis-queue")],  # TR11 B
    ]),
    "M5": ("sync no longer recovers", [
        [(r'\n\t+requeuePendingSessions\(\w*\);', '\n', "sync")],
        [(r'\n\t+if \(database === db\) queuePendingSessions\(\);', '\n', "sync")],  # TR11 B
    ]),
    "M6": ("startup no longer recovers", [
        [(r'\nrequeuePendingSessions\(\w*\);', '\n', "index.ts")],
        [(r'\nstartAnalysisQueue\(\);', '\n', "index.ts")],
        [(r'\nqueuePendingSessions\(\);', '\n', "index.ts")],  # TR11 B
    ]),
    "M7": ("retry accepts a non-failed session", [
        [(r'if \(session\.status !== "failed"\) return \{ ok: false, reason: "not_failed" \};', '')],
        [(RETRY_409_T11.format('status !== "failed"', 'Only failed sessions can be retried'), '', "routes"), (r" AND status = 'failed' AND deleted_at IS NULL\"", ' AND deleted_at IS NULL"')],  # TR11 B: route check and SQL guard
        [(r" AND status = 'failed' AND deleted_at IS NULL\"", ' AND deleted_at IS NULL"')],
    ]),
    "M8": ("retry accepts no patient", [
        [(r'if \(session\.patient_id === null\) return \{ ok: false, reason: "no_patient" \};', '')],
        [(r'if \(session\.patient_id === null\) return \{ ok: false, reason: "no_patient" \};', '', "db.ts")],
        [(RETRY_409_T11.format('patient_id === null', 'Session has no patient'), '', "routes")],  # TR11 B
    ]),
    "M9": ("retry never queues", [
        [(r'enqueueAnalysis\((?:\w+, )?retried\.session\.id\);', '')],
        [(r'enqueueAnalysis\(reset\.id\);', '', "routes")],  # TR11 B
    ]),
    "M10": ("upload waits for the analysis", [[WAIT]]),
    "M11": ("assign never queues", [
        [(r'enqueueAnalysis\((?:\w+, )?assigned\.session\.id\);', '')],
        [(r'enqueueAnalysis\((?:\w+, )?session\.id\);', '', "routes")],
    ]),
    "M13": ("no \"Uploaded!\" message", [
        [(r'\{uploaded && \(', '{false && (', "PatientDetail")],
        [(r'\{notice && ', '{false && ', "PatientDetail")],
    ]),
    "M14": ("no Retry button on cards", [[(r'session\.status === "failed" && \(', '(session.status as string) === "nope" && (', "PatientDetail")]]),
    "M15": ("polling removed", [
        [(r'if \(!active\) return;', 'return;')],
        [(r'if \(!hasPending\) return;', 'return;', "PatientDetail"), (r'if \(!pending\) return;', 'return;', "SessionDetail")],
        [(r'if \(!anyPending\) return;', 'return;', "PatientDetail"), (r'if \(!pending\) return;', 'return;', "SessionDetail")],  # TR11 B
    ]),
    "M16": ("\"Uploading…\" put back", [
        [(r'\{uploaded && \(', '<p>Uploading…</p>{uploaded && (', "PatientDetail")],
        [(r'\{notice && ', '<p>Uploading…</p>{notice && ', "PatientDetail")],
    ]),
}


def sources(root):
    out = []
    for d in ("backend/src", "ui/src"):
        for f in glob.glob(os.path.join(root, d, "**", "*.ts*"), recursive=True):
            if ".test." not in f and "/__tests__/" not in f and "node_modules" not in f:
                out.append(f)
    return out


def try_variant(root, edits):
    files = {f: open(f).read() for f in sources(root)}
    changed = {}
    for edit in edits:
        pat, rep = edit[0], edit[1]
        only = edit[2] if len(edit) > 2 else None  # optional: a substring the file path must contain
        hits = [(f, len(re.findall(pat, changed.get(f, t)))) for f, t in files.items() if not only or only in f]
        hits = [(f, n) for f, n in hits if n]
        total = sum(n for _, n in hits)
        if total != 1:
            return f"{total} matches of {pat[:70]!r}"
        f = hits[0][0]
        changed[f] = re.sub(pat, rep, changed.get(f, files[f]), count=1)
    for f, t in changed.items():
        open(f, "w").write(t)
    return None


def main():
    if sys.argv[1] == "--ids":
        print("\n".join(f"{k}\t{v[0]}" for k, v in BREAKS.items()))
        return
    root, mid = sys.argv[1], sys.argv[2]
    errs = []
    for edits in BREAKS[mid][1]:
        e = try_variant(root, edits)
        if e is None:
            print("APPLIED")
            return
        errs.append(e)
    print("NOFIT " + " / ".join(errs))


main()
