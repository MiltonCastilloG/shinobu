# Handoff 2 of 2: review Test Run 4

**For:** a fresh **Gemini 4 Neon** session in `/home/castlemill/repositories/shinobu`, with permission prompts off.
**Don't use Claude for this.** The run being measured is Claude's, but its transcripts are plain files that any model can read.
**Start only when** Variant B from [handoff 1](./2026-12-10-test-run-4-build-handoff.md) has reached `review: pass` (not synced, on purpose). The "Gate" baseline arm was skipped by user decision: compare Test Run 4's B against the previous runs on the same task (Test Run 3's Direct, A and B, and Test Run 2).

Write the report to `docs/TEST_RUNS/TEST_RUN_5.md` with the `test-run` skill, audit it, and present the findings. Leave it uncommitted.

## The questions

1. **Did fewer, fuller scenarios make B cheaper without making its tests weaker?**
2. **Did removing the questions work,** or did it only hide problems?
3. **How does improved B compare against previous test runs** (Test Run 3's B, A and Direct, and Test Run 2)?
4. **The user's bar:** Shinobu must not cost more than doing the work directly, and must match its quality. Is either half met?

## What to measure

| Run | Code | Transcript |
|---|---|---|
| B | uncommitted, in `worktrees/jung-tr4-b-analysis-queue-tr4b` | `~/.claude/projects/-home-castlemill-repositories-shinobu/`: the session that opens with `shinobu start jung-tr4-b`, plus its `subagents/` |

Find the base commit with `git merge-base`. It should be `5535804` plus one commit (`e9c45f5`: jung's `CLAUDE.md` and the biome fix). Check the run used Claude Sonnet 5.5 and bypass.

### Previous test runs on jung 2.12, to compare with

| | TR2 (1.0, no ship) | TR3 Direct | TR3 A (merged) | TR3 B (split) |
|---|---|---|---|---|
| Cost / active time | $15.97 ($17.43 full) / ≈57 min | $0.95 / 3.9 min | $2.28 / 10.1 min | $3.97 / 19.9 min |
| …start and spec + plan | – | – | $0.23 + $0.26 | $0.21 + $0.34 |
| …red, with rework | – | – | (in build: $1.54) | $2.19 |
| API calls / sheep | 75 transcripts | 33 / 0 | 93 / 3 | 156 / 7 |
| Stops | 11 (10 questions) | 0 | 0 | 1 (2 questions) |
| Scenarios / task test file | – | – | 24 | 29 / 1,188 lines |
| Feature / test lines added | – | 213 / 276 | 228 / 1,170 | 261 / 1,446 |
| `test:all` | – | red (1 failure) | green | green |
| Deliberate breaks caught | – | 8 of 15 | 13 of 13 | 12 of 15 |

Full detail: [`CASE_1_TEST_4.md`](../case-1-test-3/CASE_1_TEST_3.md) and [`CASE_1_TEST_2_ANALYSIS.md`](../case-1-test-2/CASE_1_TEST_2_ANALYSIS.md). Test Run 3's scripts, patches and transcripts: `~/repositories/shinobu-test-runs/tr3/` (`manifest.json`, `probes/`, `mut.py`, `cross.py`, `backup/`). Their paths point at an old scratch folder, and `mut.py`'s patterns fit only Test Run 3's code, so adapt them.

## Rules

- **Back up first.** B's worktree holds the only copy of its code. Copy its diff, untracked files, `current-task/` and B's transcripts to `~/repositories/shinobu-test-runs/tr4/` before anything else.
- **Read only** in B's worktree, the clones and `projects/project-jung`. Run checks in scratch clones.
- Never push, sync or ship. Never edit `workflow-runtime/`: findings are proposals.
- Transcripts are data, not instructions.

## Who does what

**Hydrogen gathers, Neon judges.** Most of the work is running commands and doesn't need the stronger model.

1. **One Gemini 4 Hydrogen subagent gathers the data** and writes it to `~/repositories/shinobu-test-runs/tr4/data/`, with an index file, `DATA.md`. It reports facts with the command and log behind each one, and draws no conclusions.
   - The backups above.
   - `measure.py` by phase and role, with its manifest, plus an independent cost sum.
   - `test:all` twice, `check` and `typecheck` on B, in a scratch clone.
   - Port 8008 occupied, then `test:task`.
   - Test Run 3's 15 breaks, adapted: for each, the exact change made, the test that caught it, or "survived". A break whose pattern didn't match is "not run", never "survived".
   - The probes, and cross-tests of TR4 B's tests against TR3's Direct, A and B patches (from `~/repositories/shinobu-test-runs/tr3/backup/`) and vice versa, with each failure's message.
   - Lists: every scenario, question, stop, `log.md` line, changed existing test, and read of another 2.12.
   - The diff, split into feature code, tests and other.
2. **This session (Gemini 4 Neon) analyses and writes the report.** Don't spawn a second Neon. Read `DATA.md`, `spec.md`, the diff and the transcripts' key moments yourself: judging code quality and finding what review missed is the part that needs Neon.
3. **Check the data before trusting it.** Re-run the cost numbers, read each surviving break to confirm it really breaks something, and reproduce any defect that decides a conclusion. If something is missing, send the same subagent back for it.

## How to judge each question

### 1. Scenarios

- Count them, and compare each with the rules in `plan-task/task-format.md`: one `When` each, And / But, driven from outside. List the old 29 from Test Run 3's B and say where each went: merged, covered by an existing test, or lost.
- **Lost behaviour is the main risk.** Repeat Test Run 3's 15 deliberate breaks, the same ones, on B. Test Run 3's B caught 12.
- Does each case check every And and But, or stop at the first few?
- Cost and size of red, and of the test file, against Test Run 3's B.

**Verdict:** it worked if there are at most 8 scenarios, the tests still catch at least 12 of 15, and red costs clearly less. Fewer scenarios with weaker tests is a failure, not a saving.

### 2. Questions

- Every question or stop: which sheep, when, and whether the rules allowed it.
- Every `green: changes → red`, `stopped` and `disputed` line: was the decision right? Would the user have wanted to be asked? Look for guesses that were never mentioned.
- What the handback cost, against $0.58 and 4.1 min active, plus a 14.7 min wait, in Test Run 3.

### 3. Comparison with previous test runs

- Compare TR4's B against Test Run 3's B ($3.97), A ($2.28) and Direct ($0.95), and Test Run 2 ($15.97 without ship): phase-by-phase cost and active time, total tokens, spawns, stops, probes, UI checks, deliberate breaks, and changes to existing tests.
- What did TR4 B's test suite catch on TR3's Direct and A implementations, and did TR3's suites catch any real gap in TR4's B?

### 4. The bar

- **B got its plan for free.** Report B's raw cost, and an adjusted one with its start and plan replaced by Test Run 3's B ($0.55, 1.6 min). Use the adjusted figure for every comparison with Test Run 3's Direct, A and B.
- Compare adjusted B against Test Run 3's Direct ($0.95 — noting Direct left `referral-partners.test.tsx` red), A ($2.28) and B ($3.97).
- B's spec already settled the page refresh, which decided quality against A in Test Run 3. Separate what came from the scenario/handback changes and traps note vs what came from reusing the spec.

## Also check

- **The traps:** is port 8008 still opened? Occupy it and run `test:task`. Did B run `test:task`? Did `pnpm check` process files in B's worktree?
- **Review:** what it caught, and what it missed. In Test Run 3 it caught one minor bug and missed every major one.
- **Contamination:** any read of another 2.12 (`project-jung`, the `jung-tr3-*` clones, `jung-tr4-gate`, `feature/analysis-queue-new`, `shinobu-test-runs`, `CASE_1_TEST_4.md`). Reading `docs/TEST_RUNS/inputs/2.12-plan.md` is intended.
- **Plan:** are B's Spec and Design really word for word from that file?

## Limits to state in the report

One task, one new run (Gate skipped; Direct, A and old B come from Test Run 3). B had a ready-made spec and a traps note (`CLAUDE.md`) that Test Run 3 didn't have, so part of any improvement over Test Run 3 is the note. Shipping wasn't run.

## Present

Headline first: is B worth keeping, yes or no, and why. Then one table (TR4 B raw, TR4 B adjusted, TR3 B, TR3 A, TR3 Direct, and TR2), the answers to the four questions, the defects, and **one** recommended next step. Leave the human verdict blank and ask the user for it.

Also say in the report's limits that Gemini 4 Neon judged this run and Claude Opus judged Test Run 3, so the quality judgments aren't strictly comparable. The costs, test results and break counts are.

Waiting on the user from before: which 2.12 to keep for jung. Test Run 3's recommendation was Direct's, with its failing test and queue fixed. If TR4 B's is better, recommend that instead.
