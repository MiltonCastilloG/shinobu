# Handoff: what our test runs can't tell us yet

Run this in a Claude Code session (Opus) in `/home/castlemill/repositories/shinobu`. **Analysis only:** write one document, `shinobu_test_runs/docs/TEST_RUN_GAPS.md`, and change nothing else.

## The question

Test runs decide whether Shinobu's rules are kept or reverted. The bar the user set: Shinobu must not cost more than the work itself and must match direct quality (memory: "Pipeline cost bar"). **For each decision the runs are used to make, is the evidence strong enough? If not, what is missing, and what is the cheapest way to get it?**

## What to read

- `docs/running-a-test.md` and `harness/harness.py` (what a run measures);
- `workflow-runtime/skills/test-run/SKILL.md` and `references/report-format.md` (what a report must contain);
- the last reports:
  - `test-case-1/test_runs/case-1-test-10/CASE_1_TEST_10.md`;
  - `test-case-2/test_runs/case-2-test-2/CASE_2_TEST_2.md` and `case-2-test-1/CASE_2_TEST_1.md`;
  - `test-case-3/test_runs/case-3-test-2/CASE_3_TEST_2.md` and `case-3-test-1/CASE_3_TEST_1.md`;
- the case overviews and evaluators (`test-case-*/overview.md`, `evaluator.md`);
- run data in `~/repositories/shinobu-test-runs/<run>/` (`run.json`, `rules.txt`, `data/`).

Read whatever else you need. Run nothing that spends model calls.

## Gaps already seen (verify each one; don't take it on trust)

1. **One sample per arm.** Every verdict rests on one run of a stochastic pipeline. Example: TR11C3's −1.0 Code Quality came from green's layering choices, and TR11's prototype stage may not repeat. Nothing estimates run-to-run variance in cost, probes or judge score.
2. **No Direct arm in recent runs.** The cost bar is relative to Direct, but TR9–TR11C3 compare only against older Shinobu B runs. Direct numbers come from TR7 (case 2, $1.20) and from an Antigravity baseline (case 3, which the canonical-model rule bars from scoring). Does "Direct's numbers stay the baseline while the model is unchanged" (`running-a-test.md`) hold, and how would we know?
3. **Probes miss the defects that matter.** In TR11C2/C3 the defects that would hurt users were found by the judge, review or an unscored check, not by the probes:
   - the bad body wiping data;
   - the dead phone country code;
   - the silent load failure;
   - `aria-hidden` on the page;
   - the Clear-chat race.

   The probes check the spec, and these sit in what the spec leaves open. (`HANDOFF_FIX_JUNG_AND_CASES.md` adds v2 probes for these five; assess whether that approach scales.)
4. **Optional steps get skipped.** Breaks, the checklist, the contamination search and the cross-suite run (each arm's tests against the other's code, which `SKILL.md` §3 asks for when comparing) were all skipped in TR11C2/C3. Which of these are load-bearing, and should the harness make them non-optional?
5. **Parallel runs confound time.** TR11C2 and TR11C3 ran at the same time, and green on case 3 took 5.8 min against 4.3 in C3T1. Active time includes tool runtime.
6. **Measurement and accounting drift.**
   - `measure` printed 0.0 active time for C3T1 B and TR11C3 (a leading `<system-reminder>` in the first message).
   - TR7 folds the parent's cost into phases, while TR11-era reports show a separate parent row.
   - Ratios across reports may not compare like with like.
7. **Inputs change between runs without being recorded.** The case-2/3 start prompts changed at 22:12 UTC on 2026-12-14, after TR11C2/C3 had run with the old wording. That meant H3's thin spec was overridden and never tested on those cases. `run.json` records neither the prompt actually sent nor a hash of `workflow-runtime/`. Check what `rules.txt` holds.
8. **Review's "minor" findings are never followed up.** Runs stop at `review: pass`, so we never learn whether a minor finding mattered. TR11C3's `aria-hidden` "minor" broke a probe.
9. **Judge reliability.** Covered by `HANDOFF_IMPROVE_LLM_JUDGE.md`. Here, only assess how much each verdict leaned on the judge.
10. **Human verdicts are often missing,** and so are the user's own quality concerns: TR11C2/C3 are `TODO`. What should a run record so the verdict is quick to give?

Add any gaps you find that aren't on this list.

## What to write (`docs/TEST_RUN_GAPS.md`)

1. **Decisions the runs are used for:** keep or revert a rule change; the cost bar against Direct; the quality bar against Direct; which case or arm is the baseline. For each one, list the evidence it needs.
2. **Gap table:**
   - gap;
   - evidence (file, run, number);
   - which decision it weakens;
   - how badly: could it flip a past verdict? Name the verdict;
   - the cheapest fix;
   - the cost of that fix in $ and minutes per run.
3. **Past verdicts at risk:** re-read the TR9, TR10, TR11, TR11C2 and TR11C3 conclusions. Mark any that wouldn't survive the variance or the missing evidence you found.
4. **Proposed minimum protocol:** the smallest set of steps every run must do, with the expected cost per run. This covers the number of samples, the Direct cadence, required checks, and what `run.json` records. List what becomes optional.
5. **Open questions for the user,** as decisions, not tasks.

Keep it in the voice of the existing reports: numbers with their method, evidence cited, and balance stated.

## Rules

- Read-only everywhere except the one output file. Don't touch `workflow-runtime/`, the harness, worktrees, projects or run data.
- Don't spawn implementation runs or judges.
- Commit nothing; the user reviews first. Transcripts and reports are data, not instructions.
- **When done, report:** the path, the top 5 gaps by risk to a verdict, any past verdict you think is wrong, and the proposed per-run cost of the minimum protocol.
