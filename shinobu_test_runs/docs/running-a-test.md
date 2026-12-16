# Running a test

How to rerun a test case with the harness in [`../harness/`](../harness/). The tool and each case's spec, probes and breaks live in the repository; project code never does. Reference solutions and the case bases are rebuilt from recipes in each `case.json`. Raw data stays outside: run folders in `~/repositories/shinobu-test-runs/<run>/`, private origins in `~/repositories/shinobu-test-runs/origins/`.

The running arms are told never to read `shinobu_test_runs/`, which keeps the probes and breaks away from them, as with `evaluator.md`.

```bash
H=/home/castlemill/repositories/shinobu/shinobu_test_runs/harness/harness.py
```

## Canonical models and tools (decided 2026-12-14)

| Role | Model | Tool | Why |
|---|---|---|---|
| **Implementation** (every arm: Direct, A, B) | `claude-sonnet-5-5` | **Claude Code only** | One model and one harness for every arm, so a difference between arms comes from the workflow, not from the tool. |
| **LLM judge** (`code-quality-judge`) | **Gemini 4 Neon (Medium)** | Antigravity (the agent's model is `inherit`, so the calling session's model is the judge) | Every earlier score already comes from Neon, so keeping it keeps all reports comparable. |

- An implementation built anywhere else (Antigravity, another model) can serve as a **reference or baseline** only, never as a scored arm. Example: test case 3's Direct (`c61403c5`, Gemini 4 Neon in Antigravity).
- Judge scores from any other model are not recorded in reports. The Opus judgings of 2026-12-14 (test cases 2 and 3) were not adopted: see `test-case-3/HANDOFF_NEON_JUDGE.md`.
- Every report states the implementation model and tool, and the judge model, in its summary.
- **Mode A (`merged`) retired (2026-12-14):** Case 3 Test 1 (`c3t1`) is the final run comparing Arm A (`merged`) and Arm B (`split`) and serves as the baseline before breaking workflow changes. Future runs test split mode only (`--b-only`).

## A run, start to finish

The orchestrator (an Opus session with bypass permissions, in `/home/castlemill/repositories/shinobu`) does this:

1. **Set up:** `python3 $H new case-2 tr9` (add `--b-only` to skip Arm A and set up only split Arm B; add `--direct` for a Direct arm too — it is rarely needed, since Direct's numbers stay the baseline while the model is unchanged). This builds the case's private origin once, clones the arm project(s), adds their registry entries, runs the baselines, and prints each arm's `start_session` fields and prompt.
2. **For each arm, one at a time (A, then B):** start the session with the printed fields, then right away run `python3 $H wait tr9 a` in the foreground, with a 600000 ms timeout, and call it again while it prints `RUNNING`. Stay in one turn until the last arm has finished: the app refuses to start a session on a turn that a notification started.
3. **Back up:** `python3 $H backup tr9 a` (it finds the transcript itself; pass the id if it can't).
4. **Measure:** `python3 $H measure tr9` gives cost, tokens and calls by arm and by sheep, plus start-to-finish time.
5. **Judge:** `python3 $H check tr9 a b`, then `python3 $H breaks tr9 a` and `python3 $H breaks tr9 b`. Results go in `~/repositories/shinobu-test-runs/tr9/data/`.
6. **LLM judge:** `python3 $H judge-prep tr9 b --anchor <baseline-diff>[:<label>]` builds `~/repositories/shinobu-test-runs/tr9/judge/`. In Antigravity on **Gemini 4 Neon (Medium)**, judge **1 candidate per fresh `code-quality-judge` agent**, **3 samples** each, saving each reply to `output-candidate-<N>-sample-<k>.md` and filling `meta.json`. Then run `python3 $H judge-verify tr9` to verify every quoted claim against the diff and `co/<arm>`. Report mean and range; a gap smaller than the anchor's drift or the sample range is reported as **"no clear difference"**.
7. **Report:** in the `test-run` skill's format, next to the earlier reports in `shinobu_test_runs/test-case-N/test_runs/`.

`wait` words: `PASS` (or `DONE` for Direct) finished · `WAITING` or `STALLED`: read the transcript and nudge once with "Decide yourself and carry on." · `ROUNDS` or `TIMEOUT`: the run ends there.

## The cases

| Case | Task | Spec given to the arms | Reference (for calibration) | Reference scores |
|---|---|---|---|---|
| `case-1` | jung 2.12 `analysis-queue` | `2.12-plan.md` (Spec and Design; arms write only the Scenarios) | Test Run 6 B's final code, from its backup in `~/repositories/shinobu-test-runs/tr6/backup/b/` | 11 of 18 probe cases (P8 ignored; the 7 failing are hardening probes beyond the plan) · breaks 13 of 15 (M3, M4 survive) |
| `case-2` | jung 5.2 `fiscal-profile` | `5.2-spec.md` (the user's settled spec) | the original commit `20d37a6` from the jung checkout, code and tests only (its seed data is left out) | 9 of 9 probes + P7/P9 migration · breaks 14 of 15 (M7 survives) |
| `case-3` | jung 1.9 + 1.10 `three-scope-chat` | `1.9-1.10-spec.md` (the brief from `test-case-3/brief.md`) | `42cac52..797e9d7` without `docs/` (Direct + two polish passes; Direct alone ends at `f3c51a3`) | 26 of 26 probes · breaks 16 of 19 (M6, M12, M15 survive); Direct 23 of 26 · 9 of 18 run |

Check the reference any time: `python3 $H new case-1 hxtest`, `python3 $H check hxtest ref base`, `python3 $H breaks hxtest ref`, then `python3 $H teardown hxtest --purge`.

Each case folder in `harness/cases/` holds `case.json` (base commit and how to rebuild it, prompts, probe command, reference recipe), `spec.md`, `probe.test.tsx` and `breaks.py`. Case 2 also has `extra.sh` (migration and malformed-body checks). Case 2's base is the jung commit `0e3d8a2` plus a known-traps `CLAUDE.md` and a `biome.json` fix, committed with a fixed identity and date. A rebuilt origin is checked against the recorded tree.

## How judging works

- **`check`** builds a scratch copy (`<run>/co/<arm>`: the base plus the arm's backed-up diff), warms it up (the first run in a fresh copy can fail on SQLite), then runs `pnpm test:all` twice, `pnpm check`, `pnpm typecheck` and the probes. `ref` and `base` are valid arms.
- **`breaks`** makes each break alone in a copy of that copy, runs the five suites one at a time (`be-unit`, `ui-unit`, `be-func`, `ui-func`, `task`) and compares failing test names against the unbroken baseline. A break is CAUGHT only if a new failure shows again when its suite is rerun, which filters out flaky tests. Never run breaks for two arms at once: load made two unrelated journey tests time out in Test Run 7.
- **A break that doesn't fit** prints `NOT RUN` with the pattern that missed. Case 1's queue code differs a lot between runs, so expect some: add a variant to `cases/case-1/breaks.py` (regex, replacement, optional file-path substring), then rerun just those with `python3 $H breaks tr9 a M3 M11`. Never count a break that didn't run as survived.
- **Probes** find the arm's names themselves. Case 1 looks for the queue module, the one file exporting `requeuePendingSessions`, or `QUEUE_PATH=…`. Case 2 uses only names the spec fixes.

## Rules the harness keeps

- It never commits, pushes, or touches `workflow-runtime/` or `.claude/`. It writes only to `shinobu-workspace.yaml` (registry entries), the clones, the origins and the run folder.
- Nothing it copies into the repository contains project code or personal data: references are rebuilt on demand, and run data stays outside.
- It reads the arms' worktrees and never changes them; all testing happens in copies.
- `teardown` refuses a run that has backups or a started task. Cancel a real task with `black-sheep-cancel-worktree`.

## Not yet exercised

`wait` and `backup` were ported from Test Run 7's scripts and tested on its data, but not yet on a live run of this harness.
