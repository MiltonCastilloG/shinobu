# shinobu_test_runs

Everything about measuring Shinobu against real tasks, by test case. A test case is one task on one project, run any number of times.

```text
shinobu_test_runs/
  test-case-1/                       jung 2.12 analysis-queue: what has been done so far
    definition.md                    the task, base commits, arms, how it was run, how it was judged
    overview.md                      numbers only
    NEXT_STEPS.md                    the Stage 4 criteria and step plan the runs were judged against
    test_runs/
      case-1-test-1/                 jung 2.13 patient-list-sort (a different task, kept here on purpose)
      case-1-test-2/                 Shinobu 1.0 on 2.12
      case-1-test-3/                 Direct, A, B on 2.12
      case-1-test-4/..case-1-test-10/  Shinobu 2.0 / 3.0 runs on 2.12
  test-case-2/                       jung 5.2 fiscal-profile-and-recipient-fields
    definition.md                    task, base, arms, setup steps, what each result would tell us
    brief.md                         the task as the arms get it (nothing else is handed over)
    evaluator.md                     NOT for the arms: checklist, probes, breaks, how the solution looks
    overview.md                      numbers only
    test_runs/                       case-2-test-1/, case-2-test-2/
  test-case-3/                       jung 1.9 + 1.10 three-scope-chat: Direct baseline + C3T1 (final A vs B baseline; Mode A retired after C3T1)
    definition.md                    task, base, arms, setup steps, what each result would tell us
    brief.md                         the task as the arms get it
    evaluator.md                     NOT for the arms: checklist, probes, breaks
    overview.md                      numbers only
    test_runs/                       direct-baseline/, case-3-test-1/, case-3-test-2/
  docs/
    running-a-test.md                how to rerun a test case with the harness
  harness/
    harness.py                       one CLI: new, prompts, wait, backup, measure, check, breaks, teardown
    cases/case-1/, case-2/, case-3/  per case: case.json, spec, probes, deliberate breaks (no project code)
```

Raw data (transcripts, scripts, clones, backups) lives outside the repository in `~/repositories/shinobu-test-runs/`.

**To rerun a test case,** follow [`docs/running-a-test.md`](docs/running-a-test.md). `harness.py new <case> <run>` sets a run up and prints the prompts; `wait`, `backup`, `measure`, `check` and `breaks` do the rest. Both cases are calibrated against their reference solutions. Direct is optional (`--direct`).

## Rules

- **Name runs per case:** `test-case-<C>/test_runs/case-<C>-test-<N>/CASE_<C>_TEST_<N>.md`, with short harness run ID `c<C>t<N>` (e.g., `case-3-test-1` / `c3t1`). Legacy runs (`test-run-1`..`11`, `test-run-11c2`, `test-run-11c3`) were retroactively renamed to this scheme (`test-run-7` → `case-2-test-1`, `test-run-8..11` → `case-1-test-7..10`, `test-run-11c2` → `case-2-test-2`, `test-run-11c3` → `case-3-test-2`).
- **A test case's root defines the test; `test_runs/` holds what happened.**
- **Keep `evaluator.md` away from running arms.** See `test-case-2/definition.md` §5 step 5.
- **Overview numbers come from a report and name it.**

## Where files used to be

| Old path | Now |
|---|---|
| `docs/TEST_RUNS/TEST_RUN_1.md`, `TEST_RUN_1_ANALYSIS.md` | `test-case-1/test_runs/case-1-test-1/` |
| `docs/TEST_RUNS/TEST_RUN_2.md`, `TEST_RUN_2_ANALYSIS.md` | `test-case-1/test_runs/case-1-test-2/` |
| `docs/TEST_RUNS/TEST_RUN_4.md` (reports Test Run 3) | `test-case-1/test_runs/case-1-test-3/CASE_1_TEST_3.md` |
| `docs/TEST_RUNS/TEST_RUN_5.md` (reports Test Run 4) | `test-case-1/test_runs/case-1-test-4/CASE_1_TEST_4.md` |
| `docs/TEST_RUNS/NEXT_STEPS.md` | `test-case-1/NEXT_STEPS.md` |
| `docs/TEST_RUNS/inputs/2.12-plan.md` | `test-case-1/test_runs/case-1-test-4/inputs/2.12-plan.md` |
| `docs/tasks/2026-12-08-test-run-2-analysis-handoff.md` | `test-case-1/test_runs/case-1-test-2/` |
| `docs/tasks/2026-12-10-test-run-4-build-handoff.md`, `…-review-handoff.md`, `2026-12-11-review-test-run-4-handoff.md` | `test-case-1/test_runs/case-1-test-4/` |

Text inside the moved files still names the old paths where it did at the time; this table is the map.
