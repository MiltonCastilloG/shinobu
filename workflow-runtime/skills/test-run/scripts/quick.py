#!/usr/bin/env python3
"""Quick test run: replay one stage of a saved Shinobu run with the current rules.

  quick.py red | green | refactor | review     replay that sheep, then on to review
  quick.py red --to red                        stop after that sheep
  quick.py review --dry-run                    set up and print the prompts; spends nothing
  quick.py summary <run dir>                   print a past run's summary again

It clones the project, restores the checkpoint saved just before the stage, runs each sheep
headless (`claude -p`), stops at the first handback or review verdict, checks the result, and
prints a short summary. Chains skip refactor unless it is the stage you name. It never commits
or pushes, and it leaves the workspace and the run worktrees alone.

It does not test Shinobu herself, loops, or plan. Compare replays only with replays.
Settings are in quick.json next to this file. See "Quick runs" in ../SKILL.md.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
import measure  # noqa: E402

STAGES = ["red", "green", "refactor", "review"]
# Log lines that send the task elsewhere end the chain.
GOES_ON = re.compile(r"^(red|green|refactor): done")


def sh(cmd, cwd, log=None, env=None, timeout=900):
    """Run a command; return (exit code, output). A timeout is exit 124."""
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, env=env, timeout=timeout, text=True,
                           executable="/bin/bash", stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        code, out = r.returncode, re.sub(r"\x1b\[[0-9;]*m", "", r.stdout)
    except subprocess.TimeoutExpired as e:
        raw = e.stdout or b""
        code, out = 124, (raw if isinstance(raw, str) else raw.decode(errors="replace")) + "\nTIMEOUT"
    if log:
        with open(log, "w") as f:
            f.write(out)
    return code, out


def must(cmd, cwd):
    code, out = sh(cmd, cwd)
    if code:
        sys.exit(f"setup failed: {cmd}\n{out[-1500:]}")
    return out


def clean_env():
    """The user's own CLI login, without this session's app variables or its auto-memory."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def set_up(cfg, stage, run):
    wt = os.path.join(run, "worktree")
    src = os.path.join(WORKSPACE, cfg["project"])
    cp = os.path.join(os.path.expanduser(cfg["checkpoints"]), cfg["before"][stage])
    if not os.path.isdir(cp):
        sys.exit(f"no checkpoint for {stage}: {cp}")
    must(f"git clone -q --no-tags --branch {cfg['base']} '{src}' '{wt}'", run)
    must(f"git checkout -q {cfg['commit']} && git checkout -q -b quick", wt)
    if os.path.getsize(os.path.join(cp, "code.diff")):
        must(f"git apply --whitespace=nowarn '{cp}/code.diff'", wt)
    must(f"tar xzf '{cp}/untracked.tgz' && cp -r '{cp}/current-task' .", wt)
    must(cfg["install"], wt)
    sh(cfg["warm_up"], wt)  # the first run in a fresh clone can fail on SQLite
    must(f"git rev-parse HEAD > '{run}/rules.txt' && "
         f"git diff HEAD -- workflow-runtime >> '{run}/rules.txt'", WORKSPACE)
    return wt


def prompt_for(cfg, sheep, wt):
    lines = [f"Workspace root: {WORKSPACE}", f"Worktree: {wt}", f"Base branch: {cfg['base']}"]
    if sheep != "refactor":
        lines.append(f"spec.md: {wt}/current-task/spec.md")
    if sheep == "review":
        lines.append(f"log.md: {wt}/current-task/log.md")
    lines.append("Rules: for project code and docs use only this worktree, never other folders or "
                 "branches. Ignore any other past or ongoing implementation of this task. The user "
                 "will not answer questions: decide yourself and list your decisions in the reply.")
    lines.append("Test commands: " + "; ".join(f'{k}: "{v}"' for k, v in cfg["test"].items()) + ".")
    return "\n".join(lines)


def result_lines(reply):
    """The step line after `Result:` and its indented findings, or [] if there is none."""
    at = reply.rfind("Result:")
    tail = reply[at + len("Result:"):] if at >= 0 else reply
    out = []
    for line in tail.splitlines():
        step = re.match(r"^[\s`*]*-?\s*((?:red|green|refactor|review): .*?)[`\s]*$", line)
        if not out and step:
            out.append(step.group(1))
            if not (out[0].startswith("review") or "changes" in out[0]):
                break  # only a verdict or a handback carries findings
        elif out and re.match(r"^\s*- \S", line):
            out.append("  " + line.strip())
        elif out and line.strip():
            break  # prose after the result
    return out


def run_sheep(cfg, sheep, n, run, wt):
    sid, prompt = str(uuid.uuid4()), prompt_for(cfg, sheep, wt)
    cmd = ["claude", "-p", prompt, "--agent", f"sheep-{sheep}", "--model", cfg["model"],
           "--effort", cfg["effort"], "--permission-mode", "bypassPermissions",
           "--strict-mcp-config", "--output-format", "json", "--session-id", sid,
           "--max-budget-usd", str(cfg["max_usd_per_sheep"])]
    start, err = time.time(), ""
    try:
        r = subprocess.run(cmd, cwd=WORKSPACE, env=clean_env(), text=True, capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=cfg["max_min_per_sheep"] * 60)
        try:
            data = json.loads(r.stdout)
            reply = data.get("result") or ""
            if data.get("is_error"):
                err = f"{data.get('subtype', 'error')}: {reply[:200]}"
        except ValueError:
            reply, err = "", (r.stderr or r.stdout)[-300:] or f"exit {r.returncode}"
    except subprocess.TimeoutExpired:
        reply, err = "", "timed out"
    secs = time.time() - start
    with open(os.path.join(run, f"{n}-{sheep}.reply.md"), "w") as f:
        f.write(reply or err)
    slug = re.sub(r"[^A-Za-z0-9]", "-", WORKSPACE)
    path = os.path.expanduser(f"~/.claude/projects/{slug}/{sid}.jsonl")
    m = measure.measure_run({"parents": [path]}, measure.load_prices()) if os.path.exists(path) else None
    lines = [] if err else result_lines(reply)
    row = {"sheep": sheep, "session": sid, "min": round(secs / 60, 1), "error": err, "result": lines,
           "cost": round(m["total"]["cost"], 2) if m else None,
           "output": m["total"]["output"] if m else None,
           "calls": m["total"]["calls"] if m else None,
           "unpriced": m["unknown_models"] if m else [], "models": m["models"] if m else {}}
    if lines:
        with open(os.path.join(wt, "current-task", "log.md"), "a") as f:
            f.write("\n".join(lines) + "\n")
    # The state after this sheep is a checkpoint too.
    cp = os.path.join(run, "checkpoints", f"{n}-{sheep}")
    os.makedirs(cp)
    sh(f"git --no-optional-locks diff HEAD --binary > '{cp}/code.diff'; "
       f"git ls-files -o --exclude-standard -z | tar czf '{cp}/untracked.tgz' --null -T -; "
       f"cp -r current-task '{cp}/'", wt)
    return row


def check(cfg, run, wt):
    """Suites and probes. Works in copies of the output only; probes get their own file."""
    out = {}
    for name, cmd, tries in (("run_all", cfg["test"]["run_all"], 2), ("check", cfg["test"]["check"], 1)):
        for i in range(tries):
            code, text = sh(cmd, wt, os.path.join(run, f"{name}.log"))
            if code == 0:
                break
        out[name] = {"ok": code == 0,
                     "fails": sorted(set(re.findall(r"^ ?FAIL +(.+)", text, re.M)))[:8]}
    _, text = sh(cfg["test"]["run_file"].format(test_file=cfg["test"]["test_file"]), wt)
    cases, took = re.search(r"Tests +(.+)", text), re.search(r"Duration +([\d.]+m?s)", text)
    out["task_tests"] = {"cases": cases.group(1) if cases else "?", "took": took.group(1) if took else "?"}
    pr = cfg.get("probes")
    if pr:
        src, dst = os.path.expanduser(pr["file"]), os.path.join(wt, "tests", "quickprobe.test.tsx")
        with open(src) as f:
            body = f.read()
        for a, b in pr["replace"]:
            body = body.replace(a, b)
        with open(dst, "w") as f:
            f.write(body)
        try:
            _, text = sh(pr["command"], wt, os.path.join(run, "probes.log"))
        finally:
            os.remove(dst)
        total = re.search(r"Tests +.*\((\d+)\)", text)
        fails = [x.strip() for x in re.findall(r"^ *× .*> (.+?)(?: \d+ms)?$", text, re.M)]
        out["probes"] = {"total": int(total.group(1)) if total else 0,
                         "fails": [x for x in fails if not any(x.startswith(i + " ") for i in pr["ignore"])]}
    return out


def size(cfg, wt):
    n = {"feature": [0, 0], "tests": [0, 0]}
    _, text = sh("git add -AN . && git diff HEAD --numstat -- . ':!current-task'; git reset -q", wt)
    for a, d, p in re.findall(r"^(\d+)\t(\d+)\t(.+)$", text, re.M):
        k = "tests" if re.search(cfg["test_paths"], p) else "feature"
        n[k][0] += int(a)
        n[k][1] += int(d)
    p = os.path.join(wt, cfg["test"]["test_file"])
    if os.path.exists(p):
        with open(p) as f:
            n["test_file_lines"] = sum(1 for _ in f)
    return n


def summary(d):
    out = [f"Quick run {d['name']}: {d['stage']} -> {d['ended']}", ""]
    out.append(f"{'sheep':<10}{'cost':>8}{'min':>7}{'output':>9}{'calls':>7}  result")
    for r in d["rows"]:
        res = r["error"] or (r["result"][0] if r["result"] else "no Result line")
        cost = f"${r['cost']:.2f}" if r["cost"] is not None else "?"
        out.append(f"{r['sheep']:<10}{cost:>8}{r['min']:>7}{r['output'] or 0:>9,}{r['calls'] or 0:>7}  {res[:70]}")
    out.append(f"{'total':<10}{'$%.2f' % sum(r['cost'] or 0 for r in d['rows']):>8}"
               f"{sum(r['min'] for r in d['rows']):>7.1f}")
    found = [x.strip() for r in d["rows"] for x in r["result"][1:]]
    if found:
        out += ["", "Findings:"] + [f"  {x[:150]}" for x in found[:10]]
        if len(found) > 10:
            out.append(f"  ... {len(found) - 10} more")
    c, s = d.get("checks"), d["size"]
    out.append("")
    if c:
        for k in ("run_all", "check"):
            out.append(f"{k}: " + ("green" if c[k]["ok"] else f"RED {'; '.join(x[:90] for x in c[k]['fails'][:4])}"))
        out.append(f"task tests: {c['task_tests']['cases']}, {c['task_tests']['took']}")
        if "probes" in c:
            p = c["probes"]
            out.append(f"probes: {len(p['fails'])} of {p['total']} fail" if p["total"] else "probes: did not run")
            out += [f"  {x[:100]}" for x in p["fails"]]
    out.append(f"lines: feature +{s['feature'][0]} -{s['feature'][1]}, tests +{s['tests'][0]} "
               f"-{s['tests'][1]}, task test file {s.get('test_file_lines', '?')}")
    bad = sorted({m for r in d["rows"] for m in r["unpriced"]})
    if bad:
        out.append(f"WARNING: unpriced models {bad}")
    out.append(f"files: {d['run']}")
    return "\n".join(out[:45])


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "summary":
        with open(os.path.join(sys.argv[2], "summary.json")) as f:
            print(summary(json.load(f)))
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=STAGES)
    ap.add_argument("--to", choices=STAGES, default="review")
    ap.add_argument("--config", default=os.path.join(HERE, "quick.json"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    with open(a.config) as f:
        cfg = json.load(f)
    i, j = STAGES.index(a.stage), STAGES.index(a.to)
    if j < i:
        ap.error(f"--to {a.to} comes before {a.stage}")
    chain = [s for s in STAGES[i:j + 1] if s != "refactor" or "refactor" in (a.stage, a.to)]
    name = time.strftime("%Y%m%d-%H%M%S-") + a.stage
    run = os.path.join(os.path.expanduser(cfg["out"]), name)
    os.makedirs(run)
    wt = set_up(cfg, a.stage, run)
    if a.dry_run:
        for s in chain:
            print(f"--- sheep-{s}\n{prompt_for(cfg, s, wt)}\n")
        print(f"log.md so far:\n{open(os.path.join(wt, 'current-task', 'log.md')).read()}\nset up in {run}")
        return
    rows, ended = [], "finished"
    for n, s in enumerate(chain, 1):
        print(f"{time.strftime('%T')} sheep-{s} ...", flush=True)
        row = run_sheep(cfg, s, n, run, wt)
        rows.append(row)
        first = row["result"][0] if row["result"] else ""
        if s == "review" or not GOES_ON.match(first):
            ended = row["error"] or first or "no Result line"
            break
    d = {"name": name, "stage": a.stage, "run": run, "ended": ended, "rows": rows, "size": size(cfg, wt)}
    if any(r["sheep"] != "red" for r in rows):  # after red alone the suite is red by design
        d["checks"] = check(cfg, run, wt)
    with open(os.path.join(run, "summary.json"), "w") as f:
        json.dump(d, f, indent=1)
    print("\n" + summary(d))
    past = os.path.join(os.path.dirname(run), "history.tsv")
    with open(past, "a") as f:
        f.write("\t".join(map(str, [name, "+".join(r["sheep"] for r in rows),
                                    "%.2f" % sum(r["cost"] or 0 for r in rows),
                                    "%.1f" % sum(r["min"] for r in rows), ended[:60]])) + "\n")
    with open(past) as f:
        old = [x.rstrip() for x in f if f"-{a.stage}\t" in x]
    print("\nReplays of this stage (name, sheep, $, min, ended):\n" + "\n".join(old[-5:]))


if __name__ == "__main__":
    main()
