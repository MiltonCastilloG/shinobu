#!/usr/bin/env python3
"""Measure Claude Code runs from their transcripts: tokens, cost, active time, stops, agents.

Two subcommands:

  discover  List transcripts in a Claude projects dir that match a cwd and/or time window,
            with their subagents, role, time span and cost. Use it to build the manifest.

  measure   Read a manifest (JSON) naming one or more runs and print the numbers a test-run
            report needs, as markdown (default) or JSON (--json).

Manifest shape (only "runs" and each run's "parents" are required):

{
  "runs": {
    "A": {
      "parents": ["/abs/path/to/<session>.jsonl", ...],   # sessions the user talked to
      "extra":   ["/abs/path/to/other.jsonl", ...],      # top-level transcripts that belong to
                                                         # the run but aren't user-facing
                                                         # (e.g. loop.py `claude -p` processes)
      "include_subagents": true,                         # default true: <parent>/subagents/*.jsonl
      "phases": [                                        # optional, UTC ISO timestamps, half-open
        {"name": "build", "start": "2026-12-07T16:15:20Z", "end": "2026-12-07T16:25:10Z"},
        {"name": "side request", "start": "...", "end": "...", "exclude": true}
      ],
      "window": {"start": "...", "end": "..."}           # optional: ignore entries outside it
    }
  }
}

Accounting rules (keep them stable so runs stay comparable):
- Usage is summed once per assistant message.id across all files (forked/resumed
  sessions repeat messages). '<synthetic>' messages are skipped.
- Cost uses references/prices.json; 1-hour cache writes are priced separately when the
  usage block reports them. Unknown models are reported, not guessed.
- Active time = sum of parent turns. A turn runs from a human message to the last entry
  before the next human message. AskUserQuestion waits inside a turn are subtracted.
  Turns that start in an excluded phase or outside the window are dropped.
- Entries in excluded phases count toward an "excluded" bucket, never toward totals.
- Role = subagent .meta.json agentType; else "parent" for parents; else the first
  markdown heading of the first user message (e.g. "# Sheep red" -> "extra:sheep red").
"""
import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PRICES = os.path.join(HERE, "..", "references", "prices.json")


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if t else "-"


def read_jsonl(path):
    out = []
    with open(path, errors="replace") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def content_text(msg):
    c = (msg or {}).get("content")
    if isinstance(c, list):
        return " ".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c or ""


def is_human(d):
    """A real user message, not a tool result, meta entry, command echo or notification."""
    if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
        return False
    c = d.get("message", {}).get("content")
    if isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
        return False
    t = re.sub(
        r"^(?:\s*<system-reminder>.*?</system-reminder>\s*)+",
        "",
        content_text(d.get("message")),
        flags=re.S,
    ).lstrip()
    for p in ("<command-name>", "<command-message>", "<local-command", "<system-reminder>",
              "<task-notification>", "<side-sessions-event>", "<ci-monitor-event>", "Caveat:"):
        if t.startswith(p):
            return False
    return bool(t)


def first_user_text(entries):
    for d in entries:
        if d.get("type") == "user":
            t = content_text(d.get("message"))
            if t:
                return t
    return ""


def role_of(path, parents):
    meta = path[:-len(".jsonl")] + ".meta.json"
    if os.path.exists(meta):
        try:
            return json.load(open(meta)).get("agentType") or "subagent"
        except ValueError:
            return "subagent"
    if path in parents:
        return "parent"
    for line in first_user_text(read_jsonl(path)).splitlines():
        if line.startswith("#"):
            return "extra:" + line.lstrip("#").strip().lower()[:40]
    return "extra"


def load_prices():
    p = json.load(open(PRICES))
    p.pop("_note", None)
    return p


def price(usage, model, prices, unknown):
    p = prices.get(model)
    if p is None:
        unknown.add(model)
        return 0.0
    cw = usage.get("cache_creation_input_tokens", 0) or 0
    w1 = (usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
    return ((usage.get("input_tokens", 0) or 0) * p["input"]
            + (usage.get("output_tokens", 0) or 0) * p["output"]
            + (usage.get("cache_read_input_tokens", 0) or 0) * p["cache_read"]
            + (cw - w1) * p["cache_write_5m"] + w1 * p["cache_write_1h"]) / 1e6


def run_files(run):
    parents = [os.path.expanduser(p) for p in run["parents"]]
    files = list(parents) + [os.path.expanduser(p) for p in run.get("extra", [])]
    if run.get("include_subagents", True):
        for p in parents + [os.path.expanduser(x) for x in run.get("extra", [])]:
            files += sorted(glob.glob(p[:-len(".jsonl")] + "/subagents/*.jsonl"))
    seen, out = set(), []
    for f in files:
        if f not in seen and os.path.exists(f):
            seen.add(f)
            out.append(f)
        elif not os.path.exists(f):
            print(f"warning: missing transcript {f}", file=sys.stderr)
    return parents, out


def phase_of(t, phases):
    for ph in phases:
        if ts(ph["start"]) <= t < ts(ph["end"]):
            return ph["name"], bool(ph.get("exclude"))
    return ("(unphased)" if phases else "all"), False


def in_window(t, run):
    w = run.get("window")
    return not w or (ts(w["start"]) <= t < ts(w["end"]))


def new_bucket():
    return {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "cost": 0.0, "calls": 0}


def add(b, u, c):
    b["input"] += u.get("input_tokens", 0) or 0
    b["output"] += u.get("output_tokens", 0) or 0
    b["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
    b["cache_write"] += u.get("cache_creation_input_tokens", 0) or 0
    b["cost"] += c
    b["calls"] += 1


def measure_run(run, prices):
    parents, files = run_files(run)
    phases = run.get("phases", [])
    unknown, models = set(), {}
    total, excluded = new_bucket(), new_bucket()
    by_phase, by_role = {}, {}
    agents = []  # one row per transcript
    seen_msg = set()

    for f in files:
        entries = read_jsonl(f)
        role = role_of(f, parents)
        stamps = [ts(d["timestamp"]) for d in entries if d.get("timestamp")]
        stamps = [t for t in stamps if in_window(t, run)]
        row = {"file": f, "role": role, "start": min(stamps) if stamps else None,
               "end": max(stamps) if stamps else None, "cost": 0.0, "calls": 0}
        for d in entries:
            if d.get("type") != "assistant" or not d.get("timestamp"):
                continue
            m = d.get("message") or {}
            mid, model = m.get("id"), m.get("model")
            if model == "<synthetic>" or mid in seen_msg:
                continue
            t = ts(d["timestamp"])
            if not in_window(t, run):
                continue
            seen_msg.add(mid)
            u = m.get("usage") or {}
            c = price(u, model, prices, unknown)
            name, excl = phase_of(t, phases)
            add(by_phase.setdefault(name, new_bucket()), u, c)
            if excl:
                add(excluded, u, c)
                continue
            models[model] = models.get(model, 0) + 1
            add(total, u, c)
            add(by_role.setdefault(role, new_bucket()), u, c)
            row["cost"] += c
            row["calls"] += 1
        if stamps:
            agents.append(row)

    turns, ask_wait, stops, active_by_phase = active_time(parents, run, phases)
    return {"files": len(files), "transcripts_with_calls": sum(1 for a in agents if a["calls"]),
            "models": models, "unknown_models": sorted(map(str, unknown)),
            "total": total, "excluded": excluded, "by_phase": by_phase, "by_role": by_role,
            "agents": agents, "turns": turns,
            "active_by_phase_min": {k: round(v / 60, 1) for k, v in active_by_phase.items()},
            "active_min": round(sum(t["active_s"] for t in turns) / 60, 1),
            "ask_wait_min": round(ask_wait / 60, 1), "stops": stops}


def active_time(parents, run, phases):
    """Turn list from the parents (merged, de-duplicated by uuid), plus AskUserQuestion stops."""
    ents = {}
    for p in parents:
        if not os.path.exists(p):
            continue
        for d in read_jsonl(p):
            if d.get("timestamp") and d.get("type") in ("user", "assistant", "system"):
                ents[d.get("uuid") or id(d)] = d
    ents = sorted(ents.values(), key=lambda d: d["timestamp"])
    ents = [d for d in ents if in_window(ts(d["timestamp"]), run)]

    asks = {}   # tool_use_id -> (time, question text)
    for d in ents:
        if d["type"] == "assistant":
            for x in (d["message"].get("content") or []):
                if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name") == "AskUserQuestion":
                    qs = (x.get("input") or {}).get("questions") or []
                    asks[x["id"]] = (ts(d["timestamp"]), " | ".join(q.get("question", "") for q in qs))
    waits = []  # (start, end, question)
    for d in ents:
        c = d.get("message", {}).get("content")
        if d["type"] == "user" and isinstance(c, list):
            for x in c:
                if isinstance(x, dict) and x.get("type") == "tool_result" and x.get("tool_use_id") in asks:
                    st, q = asks[x["tool_use_id"]]
                    waits.append((st, ts(d["timestamp"]), q))

    hs = [i for i, d in enumerate(ents) if is_human(d)]
    excl_iv = [(ts(p["start"]), ts(p["end"])) for p in phases if p.get("exclude")]
    turns, total_wait, by_phase = [], 0.0, {}
    for k, i in enumerate(hs):
        j = (hs[k + 1] if k + 1 < len(hs) else len(ents)) - 1
        st, end = ts(ents[i]["timestamp"]), ts(ents[j]["timestamp"])
        # busy = [st, end] minus AskUserQuestion waits minus excluded phases
        cut = [(max(s, st), min(e, end)) for s, e, _ in waits if s < end and e > st]
        # only waits inside counted time: a wait in an excluded phase was never active time
        wait = sum(b - a for a, b in subtract(merge(cut), merge(excl_iv)))
        busy = subtract([(st, end)], merge(cut + [(a, b) for a, b in excl_iv if a < end and b > st]))
        active = sum(b - a for a, b in busy)
        if active <= 0:
            continue
        total_wait += wait
        for a, b in busy:
            for name, pa, pb in phase_spans(phases, a, b):
                by_phase[name] = by_phase.get(name, 0.0) + (pb - pa)
        nxt = ts(ents[hs[k + 1]]["timestamp"]) if k + 1 < len(hs) else None
        turns.append({"start": iso(st), "phase": phase_of(st, phases)[0], "active_s": round(active, 1),
                      "ask_wait_s": round(wait, 1),
                      "idle_after_s": round(nxt - end, 1) if nxt else None,
                      "prompt": content_text(ents[i]["message"])[:160].replace("\n", " ")})
    stops = [{"at": iso(s), "phase": phase_of(s, phases)[0], "wait_s": round(e - s, 1), "question": q[:300]}
             for s, e, q in waits if not phase_of(s, phases)[1]]
    return turns, total_wait, stops, by_phase


def merge(iv):
    out = []
    for a, b in sorted(x for x in iv if x[1] > x[0]):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def subtract(base, cuts):
    out = base
    for ca, cb in cuts:
        nxt = []
        for a, b in out:
            if cb <= a or ca >= b:
                nxt.append((a, b))
                continue
            if ca > a:
                nxt.append((a, ca))
            if cb < b:
                nxt.append((cb, b))
        out = nxt
    return out


def phase_spans(phases, a, b):
    """Split [a, b] across non-excluded phases; time outside every phase goes to '(unphased)'."""
    if not phases:
        return [("all", a, b)]
    out, covered = [], []
    for p in phases:
        pa, pb = max(a, ts(p["start"])), min(b, ts(p["end"]))
        if pb > pa:
            covered.append((pa, pb))
            if not p.get("exclude"):
                out.append((p["name"], pa, pb))
    for ua, ub in subtract([(a, b)], merge(covered)):
        out.append(("(unphased)", ua, ub))
    return out


def fmt_bucket_row(name, b):
    return (f"| {name} | {b['input']:,} | {b['output']:,} | {b['cache_read']:,} | {b['cache_write']:,} "
            f"| {b['calls']} | ${b['cost']:.2f} |")


def markdown(results):
    out = []
    names = list(results)
    out.append("## Summary\n")
    out.append("| | " + " | ".join(names) + " |")
    out.append("|---|" + "---:|" * len(names))
    rows = [
        ("Active time (min)", lambda r: f"{r['active_min']}"),
        ("AskUserQuestion wait removed (min)", lambda r: f"{r['ask_wait_min']}"),
        ("Cost (list price)", lambda r: f"${r['total']['cost']:.2f}"),
        ("API calls", lambda r: f"{r['total']['calls']}"),
        ("Transcripts (with calls)", lambda r: f"{r['transcripts_with_calls']}"),
        ("Human turns", lambda r: f"{len(r['turns'])}"),
        ("AskUserQuestion stops", lambda r: f"{len(r['stops'])}"),
        ("Input / output tokens", lambda r: f"{r['total']['input']:,} / {r['total']['output']:,}"),
        ("Cache read / write", lambda r: f"{r['total']['cache_read']:,} / {r['total']['cache_write']:,}"),
        ("Excluded cost", lambda r: f"${r['excluded']['cost']:.2f}"),
    ]
    for label, fn in rows:
        out.append(f"| {label} | " + " | ".join(fn(results[n]) for n in names) + " |")
    if len(names) == 2:
        a, b = (results[n] for n in names)
        def ratio(x, y):
            return f"{y / x:.1f}x" if x else "-"
        out.append(f"\n{names[1]}/{names[0]}: active {ratio(a['active_min'], b['active_min'])}, "
                   f"cost {ratio(a['total']['cost'], b['total']['cost'])}, "
                   f"calls {ratio(a['total']['calls'], b['total']['calls'])}")

    hdr = "| {} | Input | Output | Cache read | Cache write | Calls | Cost |\n|---|---:|---:|---:|---:|---:|---:|"
    for n, r in results.items():
        out.append(f"\n## Run {n}\n")
        if r["unknown_models"]:
            out.append(f"**Unpriced models (cost understated):** {', '.join(r['unknown_models'])}\n")
        out.append("Models (calls): " + ", ".join(f"{m} ({c})" for m, c in r["models"].items()) + "\n")
        out.append("### By phase\n\n| Phase | Input | Output | Cache read | Cache write | Calls | Cost | Active (min) |"
                   "\n|---|---:|---:|---:|---:|---:|---:|---:|")
        for k, b in r["by_phase"].items():
            out.append(fmt_bucket_row(k, b) + f" {r['active_by_phase_min'].get(k, '-')} |")
        out.append("\n### By role\n\n" + hdr.format("Role"))
        for k, b in sorted(r["by_role"].items(), key=lambda kv: -kv[1]["cost"]):
            out.append(fmt_bucket_row(k, b))
        out.append("\n### Agents by role (wall time = first to last entry; nested agents overlap)\n")
        out.append("| Role | Count | Wall (min) | Cost |\n|---|---:|---:|---:|")
        agg = {}
        for a in r["agents"]:
            if a["role"] == "parent" or not a["calls"]:
                continue
            g = agg.setdefault(a["role"], [0, 0.0, 0.0])
            g[0] += 1
            g[1] += (a["end"] - a["start"]) if a["start"] else 0
            g[2] += a["cost"]
        for k, g in sorted(agg.items(), key=lambda kv: -kv[1][2]):
            out.append(f"| {k} | {g[0]} | {g[1] / 60:.1f} | ${g[2]:.2f} |")
        out.append("\n### Turns (parents)\n")
        out.append("| Start (UTC) | Phase | Active (min) | Ask wait (min) | Idle after (min) | Prompt |")
        out.append("|---|---|---:|---:|---:|---|")
        for t in r["turns"]:
            idle = f"{t['idle_after_s'] / 60:.1f}" if t["idle_after_s"] is not None else "-"
            p = t["prompt"].replace("|", "\\|")
            out.append(f"| {t['start']} | {t['phase']} | {t['active_s'] / 60:.1f} | "
                       f"{t['ask_wait_s'] / 60:.1f} | {idle} | {p} |")
        if r["stops"]:
            out.append("\n### AskUserQuestion stops\n")
            out.append("| At (UTC) | Phase | Wait (min) | Question |\n|---|---|---:|---|")
            for s in r["stops"]:
                out.append(f"| {s['at']} | {s['phase']} | {s['wait_s'] / 60:.1f} | {s['question'].replace('|', '/')} |")
    return "\n".join(out)


def cmd_measure(args):
    manifest = json.load(open(args.manifest))
    prices = load_prices()
    results = {name: measure_run(run, prices) for name, run in manifest["runs"].items()}
    if args.json:
        for r in results.values():
            for a in r["agents"]:
                a["start"], a["end"] = iso(a["start"]), iso(a["end"])
        print(json.dumps(results, indent=2, default=str))
    else:
        print(markdown(results))


def cmd_discover(args):
    prices = load_prices()
    lo = ts(args.since) if args.since else None
    hi = ts(args.until) if args.until else None
    dirs = [os.path.expanduser(d) for d in args.projects_dir] or \
        sorted(glob.glob(os.path.expanduser("~/.claude/projects/*")))
    rows = []
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
            ents = read_jsonl(f)
            stamps = [ts(e["timestamp"]) for e in ents if e.get("timestamp")]
            if not stamps:
                continue
            if (lo and max(stamps) < lo) or (hi and min(stamps) >= hi):
                continue
            cwds = {e.get("cwd") for e in ents if e.get("cwd")}
            if args.cwd_contains and not any(args.cwd_contains in c for c in cwds):
                if not (args.grep and any(args.grep in json.dumps(e) for e in ents[:50])):
                    continue
            subs = glob.glob(f[:-len(".jsonl")] + "/subagents/*.jsonl")
            cost, unknown, seen = 0.0, set(), set()
            for e in ents:
                m = e.get("message") or {}
                if e.get("type") == "assistant" and m.get("id") not in seen and m.get("model") != "<synthetic>":
                    seen.add(m.get("id"))
                    cost += price(m.get("usage") or {}, m.get("model"), prices, unknown)
            first = first_user_text(ents)
            head = next((l for l in first.splitlines() if l.strip()), "")[:100]
            rows.append((min(stamps), f, max(stamps), sorted(cwds), len(subs), cost, head))
    for st, f, en, cwds, nsub, cost, head in sorted(rows):
        print(f"{iso(st)} -> {iso(en)}  {f}\n    cwd={','.join(cwds)}  subagents={nsub}  "
              f"own_cost=${cost:.2f}\n    first: {head!r}")
    print(f"\n{len(rows)} transcript(s).", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("discover", help="list candidate transcripts")
    d.add_argument("--projects-dir", action="append", default=[],
                   help="~/.claude/projects/<slug> dir; repeatable; default all")
    d.add_argument("--cwd-contains", help="keep transcripts whose cwd contains this string")
    d.add_argument("--grep", help="also keep transcripts whose first 50 entries contain this string")
    d.add_argument("--since", help="UTC ISO time; drop transcripts that ended before it")
    d.add_argument("--until", help="UTC ISO time; drop transcripts that started at/after it")
    d.set_defaults(fn=cmd_discover)
    m = sub.add_parser("measure", help="measure runs named in a manifest")
    m.add_argument("manifest")
    m.add_argument("--json", action="store_true")
    m.set_defaults(fn=cmd_measure)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
