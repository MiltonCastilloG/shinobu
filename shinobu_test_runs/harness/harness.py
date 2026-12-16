#!/usr/bin/env python3
"""Shinobu test-run harness: one command per step, for any test case in cases/.

  harness.py new <case> <run> [--direct]   private origin, clones, registry entries, baselines; prints the prompts
  harness.py prompts <run>                 the start_session fields and prompts for each arm
  harness.py wait <run> <arm>              wait up to 9 min; prints RUNNING, PASS, DONE, WAITING, ROUNDS, STALLED or TIMEOUT
  harness.py backup <run> <arm> [id]       save code and transcripts (finds the transcript itself when id is omitted)
  harness.py check <run> <arm>...          scratch copy, test:all x2, check, typecheck, probes, case extras (arm may be ref or base)
  harness.py breaks <run> <arm> [ids...]   the case's deliberate breaks, one at a time, against the arm's own suites
                                           (with ids: rerun only those and merge into the saved results)
  harness.py measure <run>                 cost, tokens, calls by run and by sheep (test-run skill's measure.py)
  harness.py judge-prep <run> <arm> [--anchor <diff>[:<label>]]... [--rubric v1|v2] [--out <dir>]
                                           build anonymized single-candidate judge bundle with leak check
  harness.py judge-verify <run-or-dir>     verify every quoted claim in judge outputs against diff + co/<arm>
  harness.py teardown <run> [--purge]      remove clones and registry entries of a run that was never started (dry runs)

Default arm is b (Shinobu); direct only when created with --direct.
Lives in shinobu_test_runs/harness/ (tool and case files: specs, probes, breaks, no project code).
Raw data stays outside the repository: run folders in ~/repositories/shinobu-test-runs/<run>/, private origins in
~/repositories/shinobu-test-runs/origins/. Reference solutions and bases are rebuilt from recipes in case.json.
Nothing here commits, pushes or touches workflow-runtime/. How to run a test: shinobu_test_runs/docs/running-a-test.md.
"""
import glob, json, os, random, re, shutil, subprocess, sys, time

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


def cmd_new(case, run, direct=False):
    if not re.fullmatch(r"[a-z0-9]+", run):
        sys.exit("run name: lowercase letters and digits only, e.g. tr9")
    c = case_cfg(case)
    d = os.path.join(R, run)
    if os.path.exists(d):
        sys.exit(f"{d} exists: pick a new run name")
    arms = ["b"] + (["direct"] if direct else [])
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
        prompt = tmpl.format(project=n["project"], slug=n["slug"], spec=spec, task=c["task"])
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
    ign = set(c.get("probe_ignore", []))

    def collect(id_pat):
        case = rf"^\s*{{}} (?:.*? > )?(({id_pat})\b.*?)(?: \d+ms)?$"
        p = sorted({m.group(1) for m in re.finditer(case.format("✓"), out, re.M) if m.group(2) not in ign})
        f = sorted({m.group(1) for m in re.finditer(case.format("[×✗]"), out, re.M) if m.group(2) not in ign})
        return p, f

    p1, f1 = collect(r"[PU]\d+\w*")
    p2, f2 = collect(r"V\d+\w*")
    return (p1, f1), (p2, f2), out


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
        (p1, f1), (p2, f2), out = run_probes(r, co, arm)
        open(f"{r['dir']}/data/check-{arm}-probes.log", "w").write(out)
        if not p1 and not f1 and not p2 and not f2:
            lines.append("probes: the probe file did not load (expected on the base); see check-%s-probes.log" % arm)
        else:
            ids1 = sorted({x.split()[0] for x in f1})
            lines.append(f"probes v1 passed {len(p1)}/{len(p1) + len(f1)}" + (f"; failed {', '.join(ids1)}" if f1 else ""))
            if p2 or f2:
                ids2 = sorted({x.split()[0] for x in f2})
                lines.append(f"probes v2 passed {len(p2)}/{len(p2) + len(f2)}" + (f"; failed {', '.join(ids2)}" if f2 else ""))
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
    print(f"\nFull tables: {r['dir']}/data/measure.md. For Shinobu arms, active time = first to last entry of the parent (the app wraps the first message).")


# ---------------------------------------------------------------- judge-prep & judge-verify
JUDGE_PROMPT_V2 = """Use the code-quality-judge agent (workflow-runtime/agents/code-quality-judge.md) to score ONE anonymized candidate implementation in isolation, following /home/castlemill/repositories/shinobu/workflow-runtime/skills/test-run/references/llm-judge.md (v2). Single-candidate referenceless G-Eval (integer 1-5 per dimension); no pairwise comparison.

Task text: {task_path}
Candidate diff ({cand_label}): {diff_path}

The diff is against the base of a pnpm monorepo (backend: Hono + better-sqlite3 + @openrouter/sdk; ui: React + Vite + Tailwind; tests: vitest and node:test). For read-only context you may inspect the base code at {base_path}. Do not run anything, write any files, or look in any other folder. docs/ and current-task/ changes are excluded on purpose.

Rules:
- Use quote-before-claim for every deduction: `- [minor|moderate|severe] path:line — "<exact <=1-line quote>" -> <defect>`.
- Apply the Correctness & Robustness severity ladder strictly (severe caps at 2; moderate caps at 3; style-level robustness gaps cost at most 1 point).
- Penalize each defect in one primary dimension only.
- Do not reward verbosity.

Return ONLY the markdown block specified in llm-judge.md §4 (do not write any file). The caller will save it to {out_hint} and stamp the authoritative model from meta.json.
"""

JUDGE_PROMPT_V1 = """Use the code-quality-judge agent (workflow-runtime/agents/code-quality-judge.md) to score ONE anonymized candidate implementation in isolation using the v1 rubric (integer 1-5 per dimension, prose evidence, no pairwise comparison).

Task text: {task_path}
Candidate diff ({cand_label}): {diff_path}

The diff is against the base of a pnpm monorepo (backend: Hono + better-sqlite3 + @openrouter/sdk; ui: React + Vite + Tailwind; tests: vitest and node:test). For read-only context you may inspect the base code at {base_path}. Do not run anything, write any files, or look in any other folder. docs/ and current-task/ changes are excluded on purpose. Cite files and symbols, and do not reward length.

Return ONLY the markdown block specified in llm-judge.md §4 (do not write any file). The caller will save it to {out_hint} and stamp the authoritative model from meta.json.
"""


def mask_diff(text, run, arm):
    """Mask run/arm identifiers cleanly without leaving dangling separator seams."""
    er, ea = re.escape(run), re.escape(arm)
    out = re.sub(rf"jung-{er}-{ea}", "jung-candidate", text, flags=re.I)
    out = re.sub(rf"[-_]{er}[-_]?{ea}(?=[.\s/'\"`]|$|[-_])", "", out, flags=re.I)
    out = re.sub(rf"[-_]{er}(?=[.\s/'\"`]|$|[-_])", "", out, flags=re.I)
    out = re.sub(rf"(?<![A-Za-z0-9]){er}[-_]?{ea}(?![A-Za-z0-9])", "candidate", out, flags=re.I)
    out = re.sub(rf"(?<![A-Za-z0-9]){er}(?![A-Za-z0-9])", "candidate", out, flags=re.I)
    out = re.sub(r"-\.test\.", ".test.", out)
    return out


def check_leaks(text, run, is_anchor=False):
    """Return (errors, warnings) for any leaked run/arm/sheep identifiers or masking seams."""
    pats = [
        (r"(?<![A-Za-z0-9])tr\d+(?:c\d+)?[ab]?(?![A-Za-z0-9])", "run id (trN)"),
        (r"(?<![A-Za-z0-9])c\d+t\d+[ab]?(?![A-Za-z0-9])", "run id (cNtN)"),
        (r"(?<![A-Za-z0-9])shinobu(?![A-Za-z0-9])", "shinobu"),
        (r"(?<![A-Za-z0-9])sheep(?![A-Za-z0-9])", "sheep"),
        (rf"(?<![A-Za-z0-9]){re.escape(run)}(?![A-Za-z0-9])", f"run name ({run})"),
        (r"-candidate-", "-candidate- seam"),
    ]
    errors, warnings = [], []
    for i, line in enumerate(text.splitlines(), 1):
        for pat, desc in pats:
            m = re.search(pat, line, re.I)
            if m:
                errors.append(f"L{i} [{desc}]: {m.group(0)!r} in {line[:120]}")
        if re.search(r"-\.test\.", line):
            msg = f"L{i} [-.test. seam]: {line[:120]}"
            (warnings if is_anchor else errors).append(msg)
    return errors, warnings


def cmd_judge_prep(run, arm, anchors=None, rubric="v2", out_dir=None):
    if rubric not in ("v1", "v2"):
        sys.exit(f"unsupported rubric {rubric!r}: use v1 or v2")
    r = run_cfg(run)
    c = r["case_cfg"]
    co_arm = make_copy(r, arm)
    co_base = make_copy(r, "base")
    raw = sh("git diff HEAD~1 HEAD -- . ':!current-task' ':!docs'", cwd=co_arm, check=True).stdout
    if not raw.strip():
        sys.exit(f"empty diff in {co_arm}")
    masked = mask_diff(raw, run, arm)
    candidates = [dict(label=f"{run} {arm}", source=co_arm, co=co_arm, diff=masked, is_anchor=False)]

    for spec in (anchors or []):
        if ":" in spec and not os.path.exists(spec):
            apath, alabel = spec.rsplit(":", 1)
        else:
            apath, alabel = spec, os.path.basename(os.path.dirname(os.path.abspath(spec))) + "/" + os.path.basename(spec)
        apath = os.path.expanduser(apath)
        if not os.path.exists(apath):
            sys.exit(f"anchor diff not found: {apath}")
        adiff = open(apath).read()
        candidates.append(dict(label=f"anchor: {alabel}", source=apath, co=None, diff=adiff, is_anchor=True))

    # Leak check everything BEFORE writing any files
    all_errors = []
    for cand in candidates:
        errs, warns = check_leaks(cand["diff"], run, is_anchor=cand["is_anchor"])
        for w in warns:
            print(f"WARN ({cand['label']}): {w}", file=sys.stderr)
        for e in errs:
            all_errors.append(f"LEAK ({cand['label']}): {e}")
    if all_errors:
        sys.exit("\n".join(all_errors[:25]) + f"\n\njudge-prep aborted: {len(all_errors)} leak(s) found; nothing written.")

    jdir = os.path.expanduser(out_dir) if out_dir else os.path.join(r["dir"], "judge")
    os.makedirs(jdir, exist_ok=True)
    # Remove stale candidate/prompt/output files on re-run so mapping.json never drifts
    for stale_pat in ("candidate-*.diff", "PROMPT-candidate-*.txt", "output*.md", "verify.json"):
        for stale in glob.glob(os.path.join(jdir, stale_pat)):
            os.remove(stale)

    task_dst = os.path.join(jdir, "task.md")
    shutil.copy(os.path.join(c["dir"], "spec.md"), task_dst)

    random.shuffle(candidates)
    mapping = {}
    prompt_files = []
    tmpl = JUDGE_PROMPT_V2 if rubric == "v2" else JUDGE_PROMPT_V1
    for idx, cand in enumerate(candidates, 1):
        cname = f"Candidate {idx}"
        dname = f"candidate-{idx}.diff"
        dpath = os.path.join(jdir, dname)
        open(dpath, "w").write(cand["diff"])
        mapping[cname] = dict(file=dname, label=cand["label"], source=cand["source"], co=cand["co"], is_anchor=cand["is_anchor"])
        pname = f"PROMPT-candidate-{idx}.txt"
        ppath = os.path.join(jdir, pname)
        out_hint = os.path.join(jdir, f"output-candidate-{idx}-sample-<k>.md")
        open(ppath, "w").write(tmpl.format(
            task_path=task_dst, cand_label=cname,
            diff_path=dpath, base_path=co_base, out_hint=out_hint,
        ))
        prompt_files.append((cname, ppath))

    json.dump(mapping, open(os.path.join(jdir, "mapping.json"), "w"), indent=2)
    meta_path = os.path.join(jdir, "meta.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else dict(
        run=run,
        judge_model="TODO: exact model shown in Antigravity UI (e.g. Gemini 4 Neon (Medium))",
        date=time.strftime("%Y-%m-%d"), samples=3, notes="",
    )
    meta["run"] = run
    meta["rubric"] = rubric
    json.dump(meta, open(meta_path, "w"), indent=2)

    index_lines = [
        f"# Judge bundle for {run} (rubric {rubric})",
        "",
        "Run each candidate prompt in 3 fresh `code-quality-judge` agents (1 candidate per agent, strictly read-only).",
        "Save each reply to `output-candidate-<N>-sample-<k>.md` (k = 1, 2, 3) and fill `meta.json`.",
        f"Then run: `python3 {os.path.abspath(__file__)} judge-verify {jdir}`",
        "",
        "Prompts:",
    ] + [f"- {cname}: {ppath}" for cname, ppath in prompt_files]
    open(os.path.join(jdir, "PROMPT.txt"), "w").write("\n".join(index_lines) + "\n")
    print(f"judge bundle ready: {jdir} ({len(candidates)} candidate(s), rubric {rubric})")
    for cname, ppath in prompt_files:
        print(f"  {cname}: {ppath}")


def _norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


def _parse_diff_by_file(diff_text):
    """Map file path -> list of hunk content lines (leading diff +/-/space stripped)."""
    files = {}
    cur = None
    old_path = None
    in_hunk = False
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            cur = None
            old_path = None
            in_hunk = False
        elif line.startswith("--- a/"):
            old_path = line[6:].strip()
        elif line.startswith("--- /dev/null"):
            old_path = None
        elif line.startswith("+++ b/"):
            cur = line[6:].strip()
            files.setdefault(cur, [])
            in_hunk = False
        elif line.startswith("+++ /dev/null"):
            cur = old_path
            if cur:
                files.setdefault(cur, [])
            in_hunk = False
        elif line.startswith("@@"):
            in_hunk = True
        elif cur is not None and in_hunk:
            if line.startswith("\\ No newline at end of file"):
                continue
            content = line[1:] if line[:1] in ("+", "-", " ") else line
            files[cur].append(content)
    return files


def _find_quote_in_lines(quote, lines):
    """Return 1-based line number if normalized quote appears in lines (single line or 2-line join), else None."""
    q = _norm_ws(quote)
    if not q:
        return None
    candidates = [q]
    if q[0] in ("+", "-") and len(q) > 1:
        candidates.append(q[1:].strip())
    for cand in candidates:
        if not cand:
            continue
        for i, line in enumerate(lines, 1):
            if cand in _norm_ws(line):
                return i
        for i in range(len(lines) - 1):
            if cand in _norm_ws(lines[i] + " " + lines[i + 1]):
                return i + 1
    return None


def _verify_quote(file_path, line_num, quote, diff_by_file, co_dirs):
    """Verify quote against candidate diff and materialized co/<arm> + co/base files."""
    fp = re.sub(r"^\./+", "", file_path)
    # 1. Check matching file in diff
    matched_keys = [k for k in diff_by_file if k == fp or k.endswith("/" + fp)]
    for k in matched_keys:
        if _find_quote_in_lines(quote, diff_by_file[k]) is not None:
            return "VERIFIED", f"in diff ({k})"
    # 2. Check materialized files in co/<arm> and co/base
    for co in co_dirs:
        if not co or not os.path.isdir(co):
            continue
        full = os.path.join(co, fp)
        if not os.path.isfile(full):
            hits = [p for p in glob.glob(os.path.join(co, "**", os.path.basename(fp)), recursive=True)
                    if "/node_modules/" not in p and p.endswith(fp)]
            full = hits[0] if len(hits) == 1 else None
        if full and os.path.isfile(full):
            lines = open(full, errors="replace").read().splitlines()
            found = _find_quote_in_lines(quote, lines)
            if found is not None:
                note = f"in {os.path.basename(co)} ({fp}:L{found})"
                if line_num and abs(found - line_num) > 3:
                    note += f" [line offset: cited L{line_num}]"
                return "VERIFIED", note
    # 3. Fallback: check other files in diff individually (no cross-file join); flag as path mismatch
    for k, lines in diff_by_file.items():
        if k not in matched_keys and _find_quote_in_lines(quote, lines) is not None:
            return "VERIFIED", f"in diff ({k}) [path mismatch: cited {fp}]"
    return "REJECTED", f"quote not found in diff or co ({fp})"


CLAIM_RE = re.compile(
    r"^\s*-\s*(?:\[(minor|moderate|severe|unverifiable)\]\s*)?"
    r"`?([A-Za-z0-9_./-]+\.[A-Za-z0-9]+)(?::(\d+)(?:-\d+)?)?`?"
    r"\s*(?:—|--|-|:)\s*"
    r'(?:"(.+?)"|`([^`]+)`)'
    r"\s*(?:->|→)\s*(.*)$"
)
DIM_RE = re.compile(
    r"^\s*-\s*\*{1,2}(Architecture & Fit|Correctness & Robustness|Clarity & Simplicity|Test Clarity & Maintainability)"
    r"\s*\((\d+(?:\.\d+)?)(?:/5)?\):?\*{1,2}:?"
)
CAND_RE = re.compile(r"^\s*-\s*\*\*(Candidate \d+):?\*\*:?")


def cmd_judge_verify(target):
    jdir = os.path.expanduser(target)
    if not os.path.isdir(jdir):
        jdir = os.path.join(R, target, "judge")
    if not os.path.isdir(jdir):
        sys.exit(f"judge dir not found: {jdir}")
    mpath = os.path.join(jdir, "mapping.json")
    mapping = json.load(open(mpath)) if os.path.exists(mpath) else {}
    run_dir = os.path.dirname(os.path.abspath(jdir))
    base_co = os.path.join(run_dir, "co", "base") if os.path.isdir(os.path.join(run_dir, "co", "base")) else None

    cand_ctx = {}
    for k, v in mapping.items():
        if isinstance(v, dict):
            dfile = os.path.join(jdir, v["file"])
            co_dirs = [x for x in (v.get("co"), base_co) if x]
        else:
            num = re.search(r"\d+", k)
            dfile = os.path.join(jdir, f"candidate-{num.group(0)}.diff") if num else ""
            co_dirs = [x for x in (base_co,) if x]
        dtext = open(dfile).read() if dfile and os.path.exists(dfile) else ""
        cand_ctx[k] = (_parse_diff_by_file(dtext), co_dirs)

    outputs = sorted(glob.glob(os.path.join(jdir, "output*.md")))
    if not outputs:
        sys.exit(f"no output*.md files in {jdir}")

    report = {}
    total_verified = total_rejected = total_unquoted = total_violations = 0
    for opath in outputs:
        oname = os.path.basename(opath)
        m_fn = re.search(r"candidate-(\d+)", oname)
        cur_cand = f"Candidate {m_fn.group(1)}" if m_fn else "Candidate 1"
        cur_dim, cur_score = None, None
        dim_quoted = {}
        claims, rejected, unquoted, violations = [], [], [], []
        seen_cands = set()

        for lno, line in enumerate(open(opath, errors="replace").read().splitlines(), 1):
            mc = CAND_RE.match(line)
            if mc:
                cur_cand = mc.group(1)
                seen_cands.add(cur_cand)
                cur_dim, cur_score = None, None
                continue
            md = DIM_RE.match(line)
            if md:
                cur_dim, cur_score = md.group(1), float(md.group(2))
                seen_cands.add(cur_cand)
                dim_quoted[(cur_cand, cur_dim)] = (cur_score, 0)
                continue
            mq = CLAIM_RE.match(line)
            if mq:
                sev, fpath, ln, q1, q2, reason = mq.groups()
                quote = (q1.replace('\\"', '"') if q1 is not None else (q2 or ""))
                line_num = int(ln) if ln else None
                d_idx, co_dirs = cand_ctx.get(cur_cand, ({}, [base_co] if base_co else []))
                status, detail = _verify_quote(fpath, line_num, quote, d_idx, co_dirs)
                rec = dict(line=lno, candidate=cur_cand, dimension=cur_dim, severity=sev,
                           file=fpath, cited_line=line_num, quote=quote, status=status, detail=detail)
                claims.append(rec)
                if cur_dim and sev != "unverifiable":
                    sc, cnt = dim_quoted[(cur_cand, cur_dim)]
                    dim_quoted[(cur_cand, cur_dim)] = (sc, cnt + 1)
                if status == "VERIFIED":
                    total_verified += 1
                    if "[path mismatch" in detail:
                        print(f"  WARN L{lno} [{cur_cand} / {cur_dim}]: {detail}")
                    if cur_dim == "Correctness & Robustness" and cur_score is not None:
                        if sev == "severe" and cur_score > 2:
                            violations.append(dict(line=lno, candidate=cur_cand, text=f"Correctness scored {cur_score:g} with [severe] claim (must cap at 2)"))
                        elif sev == "moderate" and cur_score > 3:
                            violations.append(dict(line=lno, candidate=cur_cand, text=f"Correctness scored {cur_score:g} with [moderate] claim (must cap at 3)"))
                else:
                    total_rejected += 1
                    rejected.append(rec)
            elif cur_dim and cur_score is not None and cur_score < 5 and re.match(r"^\s{2,}-\s+", line):
                total_unquoted += 1
                unquoted.append(dict(line=lno, candidate=cur_cand, dimension=cur_dim, text=line.strip()))

        # Ensure every candidate parsed all 4 dimensions (prevents silent-pass on format drift)
        for cand in (seen_cands or {cur_cand}):
            parsed = [d for (c_, d) in dim_quoted if c_ == cand]
            if len(parsed) < 4:
                violations.append(dict(line=0, candidate=cand, text=f"parsed only {len(parsed)}/4 dimensions ({', '.join(parsed) or 'none'})"))

        for (cand, dim), (sc, cnt) in dim_quoted.items():
            if sc < 5 and cnt == 0:
                total_unquoted += 1
                unquoted.append(dict(line=0, candidate=cand, dimension=dim, text=f"{dim} scored {sc:g} with 0 quoted claims"))

        total_violations += len(violations)
        report[oname] = dict(verified=sum(c["status"] == "VERIFIED" for c in claims),
                             rejected=rejected, unquoted=unquoted, violations=violations)
        print(f"{oname}: {report[oname]['verified']} verified, {len(rejected)} rejected, {len(unquoted)} unquoted, {len(violations)} violations")
        for r_item in rejected:
            print(f"  REJECTED L{r_item['line']} [{r_item['candidate']} / {r_item['dimension']}]: {r_item['file']}:{r_item['cited_line'] or '?'} \"{r_item['quote']}\" ({r_item['detail']})")
        for u_item in unquoted:
            print(f"  UNQUOTED L{u_item['line']} [{u_item['candidate']} / {u_item['dimension']}]: {u_item['text'][:120]}")
        for v_item in violations:
            print(f"  VIOLATION L{v_item['line']} [{v_item['candidate']}]: {v_item['text']}")

    json.dump(report, open(os.path.join(jdir, "verify.json"), "w"), indent=2)
    print(f"Total: {total_verified} verified, {total_rejected} rejected, {total_unquoted} unquoted, {total_violations} violations (saved verify.json)")
    if total_rejected or total_unquoted or total_violations:
        sys.exit(1)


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


VALUE_OPTS = {"--anchor", "--rubric", "--out"}
BOOL_FLAGS = {"--direct", "--purge"}


def _parse_opts(rest):
    pos, flags, opts = [], set(), {}
    i = 0
    while i < len(rest):
        x = rest[i]
        if x.startswith("--") and "=" in x:
            k, v = x.split("=", 1)
            if k not in VALUE_OPTS:
                sys.exit(f"unknown option: {k}")
            opts.setdefault(k, []).append(v)
            i += 1
        elif x in VALUE_OPTS:
            if i + 1 >= len(rest) or rest[i + 1].startswith("--"):
                sys.exit(f"option {x} requires a value")
            opts.setdefault(x, []).append(rest[i + 1])
            i += 2
        elif x in BOOL_FLAGS:
            flags.add(x)
            i += 1
        elif x.startswith("--"):
            sys.exit(f"unknown flag: {x}")
        else:
            pos.append(x)
            i += 1
    return pos, flags, opts


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd, rest = a[0], a[1:]
    pos, flags, opts = _parse_opts(rest)
    {"new": lambda: cmd_new(pos[0], pos[1], "--direct" in flags),
     "prompts": lambda: cmd_prompts(pos[0]),
     "wait": lambda: cmd_wait(pos[0], pos[1]),
     "backup": lambda: cmd_backup(pos[0], pos[1], pos[2] if len(pos) > 2 else None),
     "check": lambda: cmd_check(pos[0], pos[1:]),
     "breaks": lambda: cmd_breaks(pos[0], pos[1], pos[2:] or None),
     "measure": lambda: cmd_measure(pos[0]),
     "judge-prep": lambda: cmd_judge_prep(pos[0], pos[1], opts.get("--anchor"), (opts.get("--rubric") or ["v2"])[-1], (opts.get("--out") or [None])[-1]),
     "judge-verify": lambda: cmd_judge_verify(pos[0]),
     "teardown": lambda: cmd_teardown(pos[0], "--purge" in flags)}[cmd]()


main()
