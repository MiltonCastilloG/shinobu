#!/usr/bin/env python3
"""Shinobu test-run harness: one command per step, for any test case in cases/.

  harness.py new <case> <run> [--b-only] [--direct]  private origin, clones, registry entries, baselines; prints the prompts
  harness.py prompts <run>                 the start_session fields and prompts for each arm
  harness.py wait <run> <arm>              wait up to 9 min; prints RUNNING, PASS, DONE, WAITING, ROUNDS, STALLED or TIMEOUT
  harness.py backup <run> <arm> [id]       save code and transcripts (finds the transcript itself when id is omitted)
  harness.py check <run> <arm>...          scratch copy, test:all x2, check, typecheck, probes, case extras (arm may be ref or base)
  harness.py breaks <run> <arm> [ids...]   the case's deliberate breaks, one at a time, against the arm's own suites
                                           (with ids: rerun only those and merge into the saved results)
  harness.py measure <run>                 cost, tokens, calls by run and by sheep (test-run skill's measure.py)
  harness.py teardown <run> [--purge]      remove clones and registry entries of a run that was never started (dry runs)

Arms are a and b (Shinobu merged and split), or b alone with --b-only; direct only when created with --direct.
Lives in shinobu_test_runs/harness/ (tool and case files: specs, probes, breaks, no project code).
Raw data stays outside the repository: run folders in ~/repositories/shinobu-test-runs/<run>/, private origins in
~/repositories/shinobu-test-runs/origins/. Reference solutions and bases are rebuilt from recipes in case.json.
Nothing here commits, pushes or touches workflow-runtime/. How to run a test: shinobu_test_runs/docs/running-a-test.md.
"""
import glob, json, os, re, shutil, subprocess, sys, time

S = "/home/castlemill/repositories/shinobu"
R = os.path.expanduser("~/repositories/shinobu-test-runs")
H = os.path.dirname(os.path.abspath(__file__))
ORIGINS = os.path.join(R, "origins")
PROJECTS_SLUG = "-home-castlemill-repositories-shinobu"
CLAUDE = os.path.expanduser("~/.claude/projects")
KEY = "ab" * 32
SEGMENTS = [("be-unit", "pnpm -s --filter backend test"), ("ui-unit", "pnpm -s --filter ui test"),
            ("be-func", "pnpm -s test:functional:backend"), ("ui-func", "pnpm -s test:functional:ui"),
            ("task", "pnpm -s test:task")]


def sh(cmd, cwd=None, timeout=None, check=False):
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, executable="/bin/bash", timeout=timeout)
    if check and r.returncode:
        sys.exit(f"failed: {cmd}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
    return r


def case_cfg(case):
    d = os.path.join(H, "cases", case)
    c = json.load(open(os.path.join(d, "case.json")))
    c["dir"] = d
    c["origin"] = os.path.join(ORIGINS, f"{case}.git")
    return c


def run_cfg(run):
    p = os.path.join(R, run, "run.json")
    if not os.path.exists(p):
        sys.exit(f"no run {run}: {p} missing")
    r = json.load(open(p))
    r["case_cfg"] = case_cfg(r["case"])
    r["dir"] = os.path.join(R, run)
    return r


def names(run, arm, c):
    project = f"jung-{run}-{arm}"
    slug = f"{c['slug']}-{run}{arm}"
    if arm == "direct":
        return dict(project=project, slug=None, clone=os.path.expanduser(f"~/repositories/jung-{run}-direct"),
                    work=os.path.expanduser(f"~/repositories/jung-{run}-direct"),
                    transcripts=os.path.join(CLAUDE, f"-home-castlemill-repositories-jung-{run}-direct"))
    return dict(project=project, slug=slug, clone=os.path.join(S, "projects", project),
                work=os.path.join(S, "worktrees", f"{project}-{slug}"), transcripts=os.path.join(CLAUDE, PROJECTS_SLUG))


# ---------------------------------------------------------------- new
REGISTRY_ENTRY = """  {key}:
    url: {url}
    path: projects/{key}
    git:
      default_branch: base
      remote: origin
    copy:
      - .env
      - .env.*
      - backend/.env
      - backend/.env.*
      - booking-api/.env
      - booking-api/.env.*
      - node_modules
    post_create:
      - pnpm install
    gitignore:
      - worktrees/
      - docs/archive/
    test:
      run_one: "pnpm test:task {{test_file}} -t {{case}} --reporter=verbose"
      run_all: "pnpm test:all"
      run_file: "pnpm test:task {{test_file}} --reporter=verbose"
      check: "pnpm check && pnpm typecheck"
      test_file: "tests/{{slug}}.test.tsx"
"""


FIXED = ("GIT_AUTHOR_NAME=harness GIT_AUTHOR_EMAIL=harness@localhost GIT_COMMITTER_NAME=harness "
         "GIT_COMMITTER_EMAIL=harness@localhost GIT_AUTHOR_DATE=2026-12-01T00:00:00Z GIT_COMMITTER_DATE=2026-12-01T00:00:00Z")


def ensure_origin(c):
    """Private origin with one branch, base: base_sha from base_src, plus base_steps committed on top
    (fixed identity and date, so the same recipe always gives the same commit)."""
    o = c["origin"]
    if os.path.exists(o):
        return
    os.makedirs(ORIGINS, exist_ok=True)
    sh(f"git init -q --bare {o}", check=True)
    sh(f"git -C {o} fetch -q file://{c['base_src']} {c['base_sha']}:refs/heads/base", check=True)
    sh(f"git -C {o} symbolic-ref HEAD refs/heads/base", check=True)
    if c.get("base_steps"):
        tmp = o + ".build"
        shutil.rmtree(tmp, ignore_errors=True)
        sh(f"git clone -q --no-tags -b base {o} {tmp}", check=True)
        for step in c["base_steps"]:
            sh(step.replace("{src}", c["base_src"]), cwd=tmp, check=True)
        sh(f"git add -A && {FIXED} git commit -qm {json.dumps(c['base_message'])} && git push -q origin HEAD:base", cwd=tmp, check=True)
        shutil.rmtree(tmp)
    if c.get("base_tree"):
        got = sh(f"git -C {o} rev-parse base^{{tree}}").stdout.strip()
        if got != c["base_tree"]:
            shutil.rmtree(o)
            sys.exit(f"base tree {got[:10]} differs from the recorded {c['base_tree'][:10]}: origin removed")
    for leak in c.get("leak_shas", []):
        full = sh(f"git -C {c['base_src']} rev-parse {leak}").stdout.strip()
        if full and sh(f"git -C {o} cat-file -e {full}").returncode == 0:
            shutil.rmtree(o)
            sys.exit(f"LEAK: {leak} is reachable from the base; origin removed")
    print(f"origin ready: {o} (branch base = {sh(f'git -C {o} rev-parse --short base').stdout.strip()})")


def cmd_new(case, run, direct=False, b_only=False):
    if not re.fullmatch(r"[a-z0-9]+", run):
        sys.exit("run name: lowercase letters and digits only, e.g. tr9")
    c = case_cfg(case)
    d = os.path.join(R, run)
    if os.path.exists(d):
        sys.exit(f"{d} exists: pick a new run name")
    arms = (["b"] if b_only else ["a", "b"]) + (["direct"] if direct else [])
    reg_path = os.path.join(S, "shinobu-workspace.yaml")
    reg = open(reg_path).read()
    for arm in arms:
        n = names(run, arm, c)
        if os.path.exists(n["clone"]):
            sys.exit(f"{n['clone']} exists")
        if arm != "direct" and re.search(rf"^  {n['project']}:", reg, re.M):
            sys.exit(f"registry already has {n['project']}")
    ensure_origin(c)
    os.makedirs(os.path.join(d, "data"))
    json.dump(dict(case=case, run=run, arms=arms, created=time.strftime("%Y-%m-%dT%H:%M:%S")), open(os.path.join(d, "run.json"), "w"), indent=1)
    rules = sh(f"git -C {S} rev-parse HEAD").stdout + sh(f"git -C {S} diff HEAD -- workflow-runtime").stdout
    open(os.path.join(d, "rules.txt"), "w").write(rules)
    shutil.copy(os.path.join(c["dir"], "spec.md"), os.path.join(d, c["spec_name"]))
    for arm in arms:
        n = names(run, arm, c)
        sh(f"git clone -q --single-branch --branch base --no-tags {c['origin']} {n['clone']}", check=True)
        sh("pnpm install --frozen-lockfile", cwd=n["clone"], check=True)
        print(f"cloned {n['clone']}")
    shutil.copy(reg_path, os.path.join(d, "shinobu-workspace.before.yaml"))
    import yaml
    for arm in arms:
        if arm == "direct":
            continue
        reg = reg.rstrip("\n") + "\n\n" + REGISTRY_ENTRY.format(key=names(run, arm, c)["project"], url=c["origin"])
    yaml.safe_load(reg)
    open(reg_path, "w").write(reg)
    print("registry entries added")
    for arm in arms:
        n = names(run, arm, c)
        log = os.path.join(d, "data", f"base-{arm}.log")
        ok = False
        for _ in range(2):  # the first run in a fresh clone can fail on SQLite
            r = sh(f"pnpm test:all > {log} 2>&1", cwd=n["clone"])
            if r.returncode == 0:
                ok = True
                break
        print(f"{n['project']} baseline test:all {'green' if ok else 'RED, see ' + log}")
    cmd_prompts(run)


# ---------------------------------------------------------------- prompts
def cmd_prompts(run):
    r = run_cfg(run)
    c = r["case_cfg"]
    spec = os.path.join(r["dir"], c["spec_name"])
    for arm in r["arms"]:
        n = names(run, arm, c)
        tmpl = c["prompts"][arm if arm == "direct" else "shinobu"]
        mode = " merged" if arm == "a" else ""
        prompt = tmpl.format(project=n["project"], slug=n["slug"], spec=spec, task=c["task"], mode=mode)
        title = f"{run.upper()} {'Direct' if arm == 'direct' else arm.upper()}"
        bg = ("The user asked for this run. Everything needed is in the prompt and in the spec file it names."
              if arm == "direct" else
              "The user asked for this run. The prompt is addressed to Shinobu by name, so follow the Shinobu section of CLAUDE.md in this session.")
        print(f"\n### {title}\n- initiation user_asked · context fresh · use_worktree false · model claude-sonnet-5-5 · effort medium · permission_mode bypassPermissions")
        print(f"- title `{title}` · name `{run}-{arm}`" + (f" · cwd `{n['clone']}`" if arm == "direct" else ""))
        print(f"- background: {bg}\n- prompt:\n```text\n{prompt}\n```")


# ---------------------------------------------------------------- wait
def newest(paths):
    t = 0
    for p in paths:
        for f in glob.glob(p, recursive=True):
            if "/node_modules/" in f or "/.git/" in f:
                continue
            try:
                t = max(t, os.path.getmtime(f))
            except OSError:
                pass
    return t


def cmd_wait(run, arm):
    r = run_cfg(run)
    n = names(run, arm, r["case_cfg"])
    st = os.path.join(r["dir"], f"start-{arm}")
    if not os.path.exists(st):
        open(st, "w").write(str(int(time.time())))
    t0 = int(open(st).read())
    call = time.time()
    log = os.path.join(n["work"], "current-task", "log.md")
    if arm == "direct":
        watch = [os.path.join(n["work"], "**", "*"), os.path.join(n["transcripts"], "*.jsonl")]
    else:
        watch = [os.path.join(n["work"], "**", "*"), os.path.join(n["transcripts"], "*", "subagents", "agent-*.jsonl")]

    def say(word):
        print(f"{word} (after {int((time.time() - t0) / 60)} min)")
        if os.path.exists(log):
            print("".join(open(log).readlines()[-15:]))
        sys.exit(0)

    while True:
        quiet = time.time() - max(newest(watch), t0)
        if arm == "direct":
            if quiet >= 120:
                cnt = sh(f"git -C {n['work']} rev-list --count origin/base..HEAD").stdout.strip() or "0"
                if int(cnt) > 0:
                    say("DONE")
                if quiet >= 420:
                    say("WAITING")
        else:
            lines = [l for l in (open(log).read().splitlines() if os.path.exists(log) else []) if re.match(r"^(- )?[a-z]+: ", l)]
            last = lines[-1] if lines else ""
            if "review: pass" in last and quiet >= 60:
                say("PASS")
            if (": paused" in last or ": stopped" in last) and quiet >= 300:
                say("WAITING")
            if sum("review: changes" in l for l in lines) >= 3:
                say("ROUNDS")
        if quiet >= 1200:
            say("STALLED")
        if time.time() - t0 >= 7200:
            say("TIMEOUT")
        if time.time() - call >= 540:
            say("RUNNING")
        time.sleep(15)


# ---------------------------------------------------------------- backup
def first_prompt(path):
    with open(path, errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("type") == "user":
                m = d.get("message", {}).get("content")
                return m if isinstance(m, str) else " ".join(x.get("text", "") for x in m if isinstance(x, dict))
    return ""


def find_transcript(run, arm, n):
    if arm == "direct":
        fs = sorted(glob.glob(os.path.join(n["transcripts"], "*.jsonl")), key=os.path.getmtime)
        return fs[-1] if fs else None
    key = f"shinobu start {n['project']} "
    hits = [f for f in glob.glob(os.path.join(n["transcripts"], "*.jsonl")) if key in first_prompt(f)]
    return max(hits, key=os.path.getmtime) if hits else None


def cmd_backup(run, arm, tid=None):
    r = run_cfg(run)
    n = names(run, arm, r["case_cfg"])
    f = os.path.join(n["transcripts"], tid + ".jsonl") if tid else find_transcript(run, arm, n)
    if not f or not os.path.exists(f):
        sys.exit("transcript not found: pass its id")
    b = os.path.join(r["dir"], "backup", arm)
    os.makedirs(os.path.join(b, "transcripts"), exist_ok=True)
    W = n["work"]
    base = sh(f"git -C {W} merge-base origin/base HEAD", check=True).stdout.strip()
    open(os.path.join(b, "base.txt"), "w").write(base + "\n")
    sh(f"git -C {W} diff {base} --binary > {b}/code.diff", check=True)
    sh(f"git -C {W} ls-files --others --exclude-standard -z > {b}/untracked.z", check=True)
    sh(f"tar czf {b}/untracked.tgz -C {W} --null -T {b}/untracked.z", check=True)
    if os.path.isdir(os.path.join(W, "current-task")):
        shutil.copytree(os.path.join(W, "current-task"), os.path.join(b, "current-task"), dirs_exist_ok=True)
    shutil.copy(f, os.path.join(b, "transcripts"))
    sub = f[:-6]
    if os.path.isdir(sub):
        shutil.copytree(sub, os.path.join(b, "transcripts", os.path.basename(sub)), dirs_exist_ok=True)
    print(sh(f"git -C {W} diff {base} --shortstat").stdout.strip())
    print(f"transcript {os.path.basename(f)}; files: {len(glob.glob(os.path.join(b, 'transcripts', '**', '*.jsonl'), recursive=True))}")


# ---------------------------------------------------------------- check
def make_copy(r, arm):
    c = r["case_cfg"]
    co = os.path.join(r["dir"], "co", arm)
    if os.path.exists(co):
        return co
    os.makedirs(os.path.dirname(co), exist_ok=True)
    sh(f"git clone -q --no-tags -b base {c['origin']} {co}", check=True)
    if arm == "ref":  # rebuilt from the recipe, never stored in the repository
        ref = c["reference"]
        if "repo" in ref:
            ex = " ".join(f"':(exclude){x}'" for x in ref.get("exclude", []))
            sh(f"git -C {ref['repo']} diff --binary {ref['from']} {ref['to']} -- . {ex} | git apply --binary", cwd=co, check=True)
        else:
            sh(f"git apply --binary {os.path.expanduser(ref['diff'])}", cwd=co, check=True)
            if ref.get("untracked"):
                sh(f"tar xzf {os.path.expanduser(ref['untracked'])}", cwd=co, check=True)
    elif arm != "base":
        b = os.path.join(r["dir"], "backup", arm)
        if os.path.getsize(f"{b}/code.diff"):
            sh(f"git apply --binary {b}/code.diff", cwd=co, check=True)
        sh(f"tar xzf {b}/untracked.tgz", cwd=co, check=True)
        sh("rm -rf current-task", cwd=co)
    sh(f"git add -A && git -c user.name=h -c user.email=h@h commit -qm '{arm}' --allow-empty", cwd=co, check=True)
    sh("pnpm install --frozen-lockfile", cwd=co, check=True)
    sh("pnpm --filter backend test", cwd=co)  # warm-up: the first run in a fresh copy can fail on SQLite
    return co


def run_probes(r, co, label):
    c = r["case_cfg"]
    shutil.copy(os.path.join(c["dir"], "probe.test.tsx"), os.path.join(co, "tests", "zz-probe.test.tsx"))
    out = sh(c["probe_cmd"].replace("{arm}", label) + " 2>&1", cwd=co, timeout=600).stdout
    os.remove(os.path.join(co, "tests", "zz-probe.test.tsx"))
    out = re.sub(r"\x1b\[[0-9;]*m", "", out)
    # one entry per probe case (U4 has variants), named by its id and title; ids in probe_ignore don't count
    case = r"^\s*{} (?:.*? > )?(([PU]\d+\w*)\b.*?)(?: \d+ms)?$"
    ign = set(c.get("probe_ignore", []))
    passed = sorted({m.group(1) for m in re.finditer(case.format("✓"), out, re.M) if m.group(2) not in ign})
    failed = sorted({m.group(1) for m in re.finditer(case.format("[×✗]"), out, re.M) if m.group(2) not in ign})
    return passed, failed, out


def cmd_check(run, arms):
    r = run_cfg(run)
    c = r["case_cfg"]
    for arm in arms:
        co = make_copy(r, arm)
        lines = [f"# check {run} {arm} ({time.strftime('%Y-%m-%d %H:%M')})"]
        for i in (1, 2):
            t = time.time()
            rc = sh(f"pnpm test:all > {r['dir']}/data/check-{arm}-all{i}.log 2>&1", cwd=co).returncode
            lines.append(f"test:all run {i}: exit {rc} ({int(time.time() - t)} s)")
        for name, cmd in (("check", "pnpm check"), ("typecheck", "pnpm typecheck")):
            rr = sh(f"{cmd} 2>&1", cwd=co)
            lines.append(f"{name}: exit {rr.returncode} {' '.join(re.findall(r'(Checked \d+ files|Found \d+ \w+)', rr.stdout))}")
        p, f, out = run_probes(r, co, arm)
        open(f"{r['dir']}/data/check-{arm}-probes.log", "w").write(out)
        if not p and not f:
            lines.append("probes: the probe file did not load (expected on the base); see check-%s-probes.log" % arm)
        else:
            ids = sorted({x.split()[0] for x in f})
            lines.append(f"probes passed {len(p)}/{len(p) + len(f)}" + (f"; failed {', '.join(ids)}" if f else ""))
        extra = os.path.join(c["dir"], "extra.sh")
        if os.path.exists(extra) and arm != "base":
            base = make_copy(r, "base")
            lines.append(sh(f"bash {extra} {co} {base} {r['dir']}/data 2>&1", timeout=600).stdout.strip())
        txt = "\n".join(lines)
        open(f"{r['dir']}/data/check-{arm}.txt", "w").write(txt + "\n")
        print(txt)


# ---------------------------------------------------------------- breaks
def failures(out):
    out = re.sub(r"\x1b\[[0-9;]*m", "", out)
    names_ = set()
    for m in re.finditer(r"^\s*(?:\S+ test:)?\s*× (.+?)(?: \d+ms)?$", out, re.M):
        names_.add(m.group(1).strip())
    for m in re.finditer(r"^\s*✖ (.+?)(?: \([\d.]+ms\))?$", out, re.M):
        t = m.group(1).strip()
        if t != "failing tests:" and not t.startswith("src/"):
            names_.add(t)
    return names_


def suite(co, only=None):
    fails, crashed = set(), []
    for name, cmd in SEGMENTS:
        if only is not None and name not in only:
            continue
        try:
            rr = sh(f"{cmd} 2>&1", cwd=co, timeout=600)
            out, rc = rr.stdout, rr.returncode
        except subprocess.TimeoutExpired:
            out, rc = "", 124
        f = {f"{name}: {x}" for x in failures(out)}
        fails |= f
        if rc and not f:
            crashed.append(f"{name} exit {rc}")
    return fails, crashed


def cmd_breaks(run, arm, only=None):
    r = run_cfg(run)
    c = r["case_cfg"]
    src = make_copy(r, arm)
    co = src + "-brk"
    shutil.rmtree(co, ignore_errors=True)
    sh(f"cp -a {src} {co}", check=True)
    bp = os.path.join(c["dir"], "breaks.py")
    ids = [l.split("\t") for l in sh(f"python3 {bp} --ids", check=True).stdout.strip().splitlines()]
    out_json = f"{r['dir']}/data/breaks-{arm}.json"
    res = json.load(open(out_json)) if only and os.path.exists(out_json) else {}
    if only:
        ids = [x for x in ids if x[0] in only]
    base_f, base_c = suite(co)
    print(f"baseline: {len(base_f)} failing, crashed {base_c}", flush=True)
    for mid, what in ids:
        sh("git checkout -q -- . && git clean -fdq", cwd=co)
        a = sh(f"python3 {bp} . {mid}", cwd=co).stdout.strip()
        if a != "APPLIED":
            res[mid] = dict(what=what, verdict="NOT RUN", note=a)
        else:
            f, cr = suite(co)
            new = f - base_f
            if new:  # confirm: rerun only the segments that failed, keep what fails twice
                segs = {x.split(":")[0] for x in new}
                f2, _ = suite(co, only=segs)
                new = new & f2
            verdict = "CAUGHT" if new else ("CAUGHT (crash)" if set(cr) - set(base_c) else "SURVIVED")
            res[mid] = dict(what=what, verdict=verdict, failing=sorted(new)[:5], crashed=cr)
        print(f"{mid}\t{res[mid]['verdict']}\t{what}\t{(res[mid].get('failing') or [res[mid].get('note', '')])[0][:110]}", flush=True)
    sh("git checkout -q -- . && git clean -fdq", cwd=co)
    json.dump(res, open(out_json, "w"), indent=1)
    run_ = [k for k, v in res.items() if v["verdict"] != "NOT RUN"]
    caught = [k for k in run_ if res[k]["verdict"].startswith("CAUGHT")]
    print(f"CAUGHT {len(caught)} of {len(run_)} run ({len(res)} recorded); survived: {', '.join(k for k in run_ if k not in caught) or 'none'}")


# ---------------------------------------------------------------- measure
def cmd_measure(run):
    r = run_cfg(run)
    mp = os.path.join(S, ".claude/skills/test-run/scripts/measure.py")
    runs, per = {}, {}
    for arm in r["arms"]:
        b = os.path.join(r["dir"], "backup", arm, "transcripts")
        tops = glob.glob(os.path.join(b, "*.jsonl"))
        if not tops:
            print(f"{arm}: no backup yet")
            continue
        runs[arm] = {"parents": tops}
        for f in glob.glob(os.path.join(b, "*", "subagents", "agent-*.jsonl")):
            meta = json.load(open(f.replace(".jsonl", ".meta.json")))
            per[f"{arm}: {meta.get('description', meta.get('agentType'))}"] = {"parents": [f], "include_subagents": False}
    man = os.path.join(r["dir"], "data", "manifest.json")
    json.dump({"runs": runs}, open(man, "w"), indent=1)
    out = sh(f"python3 {mp} measure {man}", check=True).stdout
    open(os.path.join(r["dir"], "data", "measure.md"), "w").write(out)
    print(out.split("## Run")[0])
    for arm, v in runs.items():
        ts = []
        for line in open(v["parents"][0], errors="replace"):
            m = re.search(r'"timestamp":"([^"]+)"', line)
            if m:
                ts.append(m.group(1))
        if ts:
            from datetime import datetime
            f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
            print(f"{arm}: start to finish {(f(max(ts)) - f(min(ts))).total_seconds() / 60:.1f} min ({min(ts)[11:19]} to {max(ts)[11:19]} UTC)")
    if per:
        man2 = os.path.join(r["dir"], "data", "manifest-sheep.json")
        json.dump({"runs": per}, open(man2, "w"), indent=1)
        d = json.loads(sh(f"python3 {mp} measure {man2} --json", check=True).stdout)
        print("| Sheep | Cost | Output | Calls | Start | End |\n|---|---:|---:|---:|---|---|")
        for k, v in sorted(d.items(), key=lambda kv: (kv[0][0], kv[1]["agents"][0]["start"] if kv[1]["agents"] else "")):
            a = v["agents"][0] if v["agents"] else {}
            print(f"| {k} | ${v['total']['cost']:.2f} | {v['total']['output']:,} | {v['total']['calls']} | {a.get('start', '-')} | {a.get('end', '-')} |")
    print(f"\nFull tables: {r['dir']}/data/measure.md. For A and B, active time = first to last entry of the parent (the app wraps the first message).")


# ---------------------------------------------------------------- teardown
def cmd_teardown(run, purge=False):
    r = run_cfg(run)
    c = r["case_cfg"]
    if glob.glob(os.path.join(r["dir"], "backup", "*", "transcripts", "*.jsonl")):
        sys.exit("this run has backups: it was a real run. Teardown is only for runs that were never started.")
    for arm in r["arms"]:
        n = names(run, arm, c)
        if arm != "direct" and os.path.exists(n["work"]):
            sys.exit(f"{n['work']} exists: a task was started. Cancel it with black-sheep-cancel-worktree, not here.")
    reg_path = os.path.join(S, "shinobu-workspace.yaml")
    reg = open(reg_path).read()
    for arm in r["arms"]:
        n = names(run, arm, c)
        if os.path.exists(n["clone"]):
            shutil.rmtree(n["clone"])
            print(f"removed {n['clone']}")
        reg = re.sub(rf"\n*^  {n['project']}:\n(?:    .*\n|\n(?=    ))*", "\n", reg, flags=re.M)
    open(reg_path, "w").write(reg.rstrip("\n") + "\n")
    print("registry entries removed")
    if purge:
        shutil.rmtree(r["dir"])
        print(f"removed {r['dir']}")


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd, rest = a[0], a[1:]
    flags = {x for x in rest if x.startswith("--")}
    pos = [x for x in rest if not x.startswith("--")]
    {"new": lambda: cmd_new(pos[0], pos[1], "--direct" in flags, "--b-only" in flags),
     "prompts": lambda: cmd_prompts(pos[0]),
     "wait": lambda: cmd_wait(pos[0], pos[1]),
     "backup": lambda: cmd_backup(pos[0], pos[1], pos[2] if len(pos) > 2 else None),
     "check": lambda: cmd_check(pos[0], pos[1:]),
     "breaks": lambda: cmd_breaks(pos[0], pos[1], pos[2:] or None),
     "measure": lambda: cmd_measure(pos[0]),
     "teardown": lambda: cmd_teardown(pos[0], "--purge" in flags)}[cmd]()


main()
