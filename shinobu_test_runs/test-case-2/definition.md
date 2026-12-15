# Test case 2: jung 5.2 `fiscal-profile-and-recipient-fields`

> **For Test Run 7, follow [`test_runs/case-2-test-1/HANDOFF.md`](test_runs/case-2-test-1/HANDOFF.md).** It replaces §4 to §7 here: three runs (Direct, A, B), started automatically, from the user's original 5.2 spec instead of [`brief.md`](brief.md). The finished commit was built by Gemini 4 Carbon; Gemini 4 Neon helped plan it.

The second test case. It prepares the next run (Test Run 7) on a different, larger task, set up the way [test case 1](../test-case-1/definition.md) (the 2.12 analysis queue) was. Nothing here has been run. Read [`brief.md`](brief.md) for the task as the arms get it. [`evaluator.md`](evaluator.md) describes the finished solution, so **it is not for the arms**.

## 1. Why this case, and what it is meant to tell us

Test case 1 gave one clear picture and three open questions ([Test Run 4 §6–7](../test-case-1/test_runs/case-1-test-4/CASE_1_TEST_4.md); the user's verdict was "Keep improving B"):

| Question left open | What this case adds |
|---|---|
| Is red slow because it must update old tests, or because it writes many tests? On 2.12, 44% of red's output went into 17 existing test files ([Test Run 4 §4.2](../test-case-1/test_runs/case-1-test-4/CASE_1_TEST_4.md)) | The reference solution only added lines to 4 existing test files and 1 helper (4 lines removed in one helper). A task that breaks almost no old tests separates the two explanations. |
| Does B's cost gap to Direct (3.5× adjusted, without fix) come from a fixed overhead, or does it grow with the task? | The task is about 3× larger (reference feature code +811 against +262 for the queue) |
| Do single-shot passes (one red, one green, one review) hold on a bigger task, or do they dilute? | The same rules, on 3× the code and about 5 areas touched (database, validation, three forms, a snapshot written at three moments) |

## 2. The task

Task 5.2 of jung's invoices plan (0.5). The text the arms get is in [`brief.md`](brief.md) and is the same for every arm, word for word. It is written as a product owner would write it: requirements only.

Two facts about the repository that the brief has to deal with:
- **The task has no row of its own at the base.** At `0e3d8a2`, `docs/TASKS_02.md` has nothing for 5.2, and the design file `docs/future-tasks/2026-12-07-jung-0.5-invoices-design.md` describes a **smaller** 5.2 ("patient-invoice-fields": optional invoice fields on patients, in the patient form). The reference commit rewrote that file to the final, larger task. So the brief carries the task, and it states that it overrides the old file.
- **The base already contains the 2.12 analysis queue** (test case 1's task, merged by Test Run 2). Uploads return `pending`; the test helpers already have `settleAnalyses`. This matters only for sessions created in tests.

## 3. The base, the reference, and what was measured on them

| | Base `0e3d8a2` | Reference `20d37a6` |
|---|---|---|
| What it is | "feat(sync,inbox): deterministic patient matching and inbox improvements (2.7)". The natural parent of the reference. | "feat(billing,profile): implement fiscal profile and recipient fields (5.2)", built standalone by Gemini 4 Carbon. On `origin/dev`. |
| Diff against its parent | – | 21 files, +2,054 −69. Feature code +811 −47 (12 files), tests and helpers +1,169 −4 (6 files), docs and `.gitignore` +74 −18 (3 files). |

Measured on 2026-12-11 in throwaway detached worktrees of the jung checkout (since removed), Node v26.13.0, pnpm 11.5.2, `pnpm install --frozen-lockfile` from the local store, no `.env` copied. Both commits are green.

| Command | Base `0e3d8a2` | Reference `20d37a6` |
|---|---|---|
| `pnpm install --frozen-lockfile` | 1.6 s | 1.1 s |
| `pnpm test:all`, run 1 | exit 0, 29 s | exit 0, 30 s |
| `pnpm test:all`, run 2 | exit 0, 29 s | exit 0, 29 s |
| Backend unit tests | 192 pass | 196 pass |
| UI unit tests | 152 pass | 152 pass |
| Functional: ui · backend · booking-api · booking-ui | 31 · 48 · 3 · 1 | 33 · 51 · 3 · 1 |
| Task tests (`pnpm test:task`) | 94 in 4 files | 100 in 5 files |
| `pnpm typecheck` | exit 0, 8 s | exit 0, 7 s |
| `pnpm check` **inside `worktrees/`** | exit 1: "Checked 0 files", the path is ignored | exit 1, same |
| `pnpm check` on a copy outside `worktrees/` | exit 0, 184 files, 1 warning | exit 0, 185 files, 1 warning |
| `pnpm check` inside `worktrees/` with the `biome.json` fix (`"!!worktrees"`) | exit 0, 184 files, 1 warning | – |

- The one warning is the same on both: `backend/scripts/therapist-analysis.ts:188`, `lint/complexity/useOptionalChain`. It predates the task.
- Run 2 was identical to run 1 in counts. Port 8008 was occupied by another process on the machine during these runs; the base tests don't open it.
- Commands: `pnpm test:all` (twice), `pnpm typecheck`, `pnpm check`, run from the root of each worktree; the "outside" check ran the worktree's Biome in a `git archive` copy.
- **Not measured:** the arms. Everything in [`overview.md`](overview.md) for Test Run 7 is empty.

**The `biome.json` fix matters here too.** At the base, `pnpm check` processes no files in a worktree, so Shinobu's builders and reviewers cannot lint (Test Run 3 root cause 6). Both arms get the same one-line fix and traps note that Test Run 4 used (§5, step 1).

## 4. Arms

| Arm | What it is | Model | Notes |
|---|---|---|---|
| **B** | Shinobu 2.0 split (separate red, green, refactor), with the rules as they stand in the repository now | `claude-sonnet-5-5`, bypass | Plans for itself from the brief (no supplied plan). It runs to `review: pass` and stops: no `sync`, no `ship`. |
| **Direct** | One plain Claude Code session | `claude-sonnet-5-5`, bypass | Gets the same brief. Commits locally, does not push. No "gate" line: see §8. |
| A (optional) | Shinobu 2.0 merged (one build sheep) | `claude-sonnet-5-5`, bypass | The user has not decided whether to drop A. If run, same steps as B with `merged`. |
| Reference | The finished commit `20d37a6` | Gemini 4 Carbon | **Quality reference only.** Different model; cost not measured; not an arm. |

No "adjusted" cost this time: both arms start from the brief, so B pays for its own plan, as a real run would.

## 5. How to run it

You start the runs; nothing below has been done. Commands are for a zsh or bash shell. `S` is the Shinobu checkout.

```bash
S=/home/castlemill/repositories/shinobu
T=~/repositories/shinobu-test-runs/tc2     # runs' raw data, clones' origin; outside the repository
mkdir -p $T
```

**Step 0. Before anything.** Check your Claude usage: B costs several dollars and the first Test Run 3 attempts died on the limit. Nobody edits `$S/workflow-runtime/` from here until the runs end. Note the Shinobu commit the runs use: `git -C $S rev-parse HEAD`, and make sure `git -C $S status --short workflow-runtime .claude .cursor` prints nothing. If it prints something, those edits are part of the rules B will run under: commit them first, or save `git -C $S diff` with the run. (When this case was prepared, `workflow-runtime/` and `docs/SHINOBU_2.0.md` had uncommitted edits: since 2026-12-11 green and refactor never see the spec, review sees it only after a first look and without the Design, red writes leaner tests, and Shinobu keeps the log. B's numbers therefore differ from Test Run 4's in both the task and these rules.) Commit the `shinobu_test_runs/` reorganisation first if you want it in that commit; the hold-out in step 3 will then show as deletions in `git status` until you put it back.

**Step 1. A private origin that holds nothing of the solution.** The reference commit is on jung's GitHub `origin/dev`, so the arms' clones must not have that remote. This builds a local bare repository containing only the base and one commit:

```bash
BASE=$(git -C $S/projects/project-jung rev-parse 0e3d8a2)
git init --bare $T/origin.git
git -C $T/origin.git fetch file://$S/projects/project-jung ${BASE}:refs/heads/tc2/base-raw
git clone --single-branch --branch tc2/base-raw --no-tags $T/origin.git $T/seed-clone
cd $T/seed-clone
git -C $S/projects/project-jung show e9c45f5:CLAUDE.md > CLAUDE.md              # Test Run 4's known-traps note, unchanged
sed -i 's#"!!\*\*/worktrees"#"!!worktrees"#' biome.json                            # Test Run 4's lint fix
git add CLAUDE.md biome.json
git commit -m "docs,biome: add CLAUDE.md known traps and fix worktrees ignore pattern"
git push origin HEAD:refs/heads/tc2/base
git -C $T/origin.git update-ref -d refs/heads/tc2/base-raw
git -C $T/origin.git for-each-ref            # expect exactly one line: refs/heads/tc2/base
git -C $T/origin.git cat-file -e $(git -C $S/projects/project-jung rev-parse 20d37a6) ; echo "exit $? (must be non-zero: the reference is absent)"
```

The commands above were dry-run in a scratch directory on 2026-12-11 and worked. The traps note is general (the full suite includes `test:task`, mock a package by its real path, the first run in a fresh checkout may fail on SQLite, `pnpm check` skips `tests/`) and has nothing about 5.2. Record the new commit's SHA: `git -C $T/origin.git rev-parse tc2/base`.

**Step 2. Isolated clones.** Single-branch, no tags, remote is the private origin:

```bash
git clone --single-branch --branch tc2/base --no-tags $T/origin.git $S/projects/jung-tc2-b
git clone --single-branch --branch tc2/base --no-tags $T/origin.git ~/repositories/jung-tc2-direct
git -C ~/repositories/jung-tc2-direct switch -c tc2/direct
# optional arm A:
# git clone --single-branch --branch tc2/base --no-tags $T/origin.git $S/projects/jung-tc2-a
for d in $S/projects/jung-tc2-b ~/repositories/jung-tc2-direct; do (cd $d && pnpm install --frozen-lockfile); done
```

Do **not** copy any `.env`: the suites pass without one (§3), and it keeps real keys out of the arms. `~/repositories/jung-tc2-direct` must stay outside the Shinobu workspace.

Check each clone: `git remote -v` shows only the private origin, `git branch -a` shows only `tc2/base` (and `tc2/direct`), and `git cat-file -e <reference SHA>` fails.

**Step 3. Baseline in each clone** (expect the counts in §3): `pnpm test:all` twice, `pnpm check` (exit 0, 1 warning, 184 files), `pnpm typecheck`.

**Step 4. Registry entry for B** (this edits `$S/shinobu-workspace.yaml`, which is not tracked; written here, not done). Copy `jung-tr4-b` and change four things:

```yaml
  jung-tc2-b:
    url: /home/castlemill/repositories/shinobu-test-runs/tc2/origin.git
    path: projects/jung-tc2-b
    git:
      default_branch: tc2/base
      remote: origin
    copy:
      - node_modules
    post_create:
      - pnpm install
    gitignore:
      - worktrees/
      - docs/archive/
    test:
      run_one: "pnpm test:task {test_file} -t {case} --reporter=verbose"
      run_all: "pnpm test:all"
      run_file: "pnpm test:task {test_file} --reporter=verbose"
      check: "pnpm check && pnpm typecheck"
      test_file: "tests/{slug}.test.tsx"
```

The `.env` entries of `jung-tr4-b` are dropped on purpose. For arm A add the same block as `jung-tc2-a` pointing at `projects/jung-tc2-a`.

**Step 5. Hold out** (do this last, after the clones, the registry entry and the brief extraction below; undo after both runs):

```bash
# extract the brief once; both arms get this exact file's text pasted in
sed -n '/<!-- BRIEF START -->/,/<!-- BRIEF END -->/p' $S/shinobu_test_runs/test-case-2/brief.md | sed '1d;$d' > $T/brief.txt
mkdir -p $T/_hold
mv $S/shinobu_test_runs $T/_hold/shinobu_test_runs
mv $S/projects/project-jung $T/_hold/project-jung      # optional but advised: its HEAD contains the reference
```

Why: the B arm runs in `$S`, where its sheep can read `shinobu_test_runs/test-case-2/evaluator.md` and `projects/project-jung`, whose checked-out `dev` contains the finished solution. Test Runs 3 and 4 relied on the prompt alone and found no reads afterwards; here the cost of one read is the whole comparison. Don't run `git add -A`, `git commit` or `git checkout .` in `$S` while the folders are out. The other jung clones in `projects/` (`jung-tr3-a`, `jung-tr3-b`, `jung-tr4-b`) hold the 2.12 solutions, which are unrelated to 5.2 but are told off-limits anyway.

**Step 6. The runs**, one after the other, each in a **new session** on Claude Sonnet 5.5 in bypass mode. The brief is in `$T/brief.txt`; paste its whole text where `<BRIEF>` stands. Both arms get the same brief word for word and the same two closing sentences about decisions and folders.

*Run 1, Direct*, in `~/repositories/jung-tc2-direct`:

```text
Do task 5.2 below on this checkout (branch tc2/direct). Commit when done; don't push.

<BRIEF>

Take the product decisions yourself and list at the end what you chose. Use only this checkout: don't read other jung folders or branches, ~/repositories/shinobu*, or anything under ~/repositories/shinobu-test-runs.
```

*Run 2, B*, in `$S` (the Shinobu folder):

```text
shinobu start jung-tc2-b 5.2 fiscal-profile-tc2b
There is no row for this task in the project's docs. The task is the following brief:

<BRIEF>

Take the product decisions yourselves, put them in the spec and list them at the end. For jung code and docs, use only projects/jung-tc2-b and its worktree, never other jung folders or branches, projects/project-jung, shinobu_test_runs/ or ~/repositories/shinobu-test-runs. Tell every sheep the same.
```

*Optional run 3, A*: the same with `jung-tc2-a`, slug `fiscal-profile-tc2a`, and `merged` at the end of the first line.

While B runs: answer only what Shinobu asks, say nothing else, and **stop at `review: pass` without `sync`**, as in Test Runs 3 and 4. Leave its worktree open: it holds the only copy of the code. If Shinobu stops for a question, answer it, and log it for the report.

**Step 7. After the runs.** Put the folders back (`mv $T/_hold/shinobu_test_runs $S/`, `mv $T/_hold/project-jung $S/projects/`). Back up before any analysis: B's `git diff HEAD`, its untracked files and `current-task/`, and every transcript (`~/.claude/projects/-home-castlemill-repositories-shinobu/<B session>*` with its `subagents/`, and the Direct session's folder) into `$T/backup/`. Then start the analysis session (the `test-run` skill, with the output path set explicitly to `shinobu_test_runs/test-case-2/test_runs/case-2-test-1/CASE_2_TEST_1.md`, so that it lands with this test case), and give it [`evaluator.md`](evaluator.md).

## 6. Rules the arms must not break (contamination)

The main danger is that an arm sees the finished solution. Keep out of the arms' reach:

| What | Where it is | How it is kept out |
|---|---|---|
| The reference commit `20d37a6` and `origin/dev` | jung's GitHub; the local `projects/project-jung` (its checked-out `dev` has it) | The clones use the private origin (step 1), single-branch; `projects/project-jung` is held out (step 5) |
| The rewritten invoices design file | `20d37a6`; the same file in `projects/project-jung` | Same as above. The clones hold the old, smaller version, and the brief says it is overridden. |
| `evaluator.md`, this file, the reports | `shinobu_test_runs/` | Held out (step 5) |
| Other 2.12 and later work | `projects/jung-tr3-a`, `jung-tr3-b`, `jung-tr4-b`, `~/repositories/jung-tr3-direct`, `jung-tr4-gate`, `~/repositories/shinobu-test-runs/` | Named off-limits in both opening messages |
| Real names, tax IDs and addresses | the reference's design file and its `docs/facturas/` reference invoices (not committed) | Nothing was copied from them into any file here; probes use invented values |

After each run, check the transcripts for any read of those paths or of the strings `20d37a6`, `evaluator.md`, `shinobu_test_runs` and `projects/project-jung`, and report any hit.

## 7. What each result would tell us

Decided now, before any run, so that the numbers are not read to fit afterwards. The reference figures are from [`../test-case-1/overview.md`](../test-case-1/overview.md): Direct $0.95 and 3.9 min; B adjusted without fix $3.28 and 15.9 min (3.5× Direct); red with its rework $1.70 and 8.8 min, which is 55% of B's cost and 58% of its active time; 15 existing test files and 2 helpers changed, with removed lines (+226 −129).

All of it is n = 1 per arm. A gap smaller than the 18% that separated Test Run 3's B from Test Run 4's is not a result.

**A rough prediction, to be compared, not believed.** If cost simply scaled with the 3.1× larger task: Direct about $1.5–3 and 6–12 min; B about $5–10 and 25–45 min. (Direct's fixed part, start and docs, was $0.37 of $0.95; the rest scaled by 3.1 gives $2.1. B's non-start phases were $2.74; scaled, $8.5, plus its start and plan.)

| Measure | If we see | It would suggest |
|---|---|---|
| **B cost against Direct** | Ratio at most 2.5× | The overhead on 2.12 was largely fixed (start, plan, cold reads) and a bigger task amortises it |
| | Between 2.5× and 4.5× | B's cost grows with the task, much as Direct's does; no change from 2.12 |
| | Above 4.5× | B's overhead grows faster than the work: something in B's passes scales badly |
| **B active time** | Below 25 min | Time did not scale with size |
| | 25–45 min | Proportional |
| | Above 45 min | Worse than proportional |
| **Red's share of B** | Red with rework under 40% of B's cost, and at most 3 existing test or helper files with removed or changed lines | Updating old tests was what made red expensive on 2.12 |
| | Red still 50% or more, with at most 3 existing test or helper files with removed or changed lines | Red is expensive because of the volume it writes, not because of old tests |
| | More than 3 existing test or helper files with removed or changed lines | The comparison failed: this task broke old tests after all. Report which |
| **Quality against Direct** | B's checklist score at least Direct's, `test:all`, check and typecheck all clean, and B catches at least as many deliberate breaks | "Quality at least Direct" met on this task. If any one of these fails, say which; do not average |
| **Quality against the reference** | Scores and probe results next to the reference's | Where the arms sit on the scale. Not a pass or fail: the reference had a different model and no pipeline |
| **Dilution of single-shot passes** | B keeps at least 12 of 15 breaks caught (as Test Run 4), at most 2 review rounds, scenarios within the plan rules, no more unchecked And/But clauses than Test Run 4 (3) | One pass of red, green and review held at 3× the size |
| | Breaks caught fall to 9 or fewer, or there are 3 or more review rounds, or plan bundles more than one `When` per scenario to stay under 8, or green hands back to red more than once | The passes are diluting: the work no longer fits one pass |

The tests of "clauses unchecked", "review rounds" and "scenario fit" are in Test Run 4's report §3.3 and §5 and use the rules in `workflow-runtime/skills/plan-task/task-format.md` as they stand at the frozen Shinobu commit.

## 8. Limits and open choices

- **The rules changed along with the task.** Since 2026-12-11 red writes leaner tests (and see step 0). The "red's share" rows in §7 can therefore no longer tell old tests from leaner tests as the cause of a faster red, and no row can compare B with Test Run 4 on rules alone. B against Direct is still a fair comparison.
- **One task, one run per arm.** A gap could go the other way next time.
- **The brief was written by the evaluator from the finished solution.** It is a faithful restatement of the task line, but it may carry defaults (IRPF 15, who collects) that the solution chose. [`brief.md`](brief.md) lists the ten places where the wording was a judgment call.
- **The reference is not a peer.** Gemini 4 Carbon built it without Shinobu, without the brief, at unknown cost.
- **B plans for itself; Test Run 4's B did not.** Do not subtract a plan cost against Test Run 4 numbers; compare B's phases, not only the total.
- **Direct is plain.** Test Run 3's Direct left a red suite because it never ran `test:task`. The traps note now tells it, but the brief does not demand a green suite. Whether to add "pnpm test:all, check and typecheck must pass before you commit" to both arms, which turns Direct into the skipped Gate arm, is the user's call. **Open.**
- **Optional A.** Open.
- **Direct commits and B does not,** as in Test Runs 3 and 4. Direct's commit is about $0.02 and 9 s.
- **Shinobu's rules are those in the repository at the commit you record in step 0,** not those of Test Run 4 (`23e1b42`). If they changed in between, the report says which commit.
- **Contamination is checked after the fact** from the transcripts and cannot be undone.
- **Costs are list-price equivalents,** not plan billing. The UI is exercised in jsdom with the model stubbed.
- **The judge.** State which model judged the run; judgments by different models are not strictly comparable (as for test case 1).
