# test_runs (test case 2)

One folder per run, named after the run. The next run is Test Run 7, so its folder is `case-2-test-1/`. Numbers continue across test cases (Test Runs 1 to 6 are in [test case 1](../../test-case-1/test_runs/)).

Each run's folder holds:
- `TEST_RUN_<n>.md`: the report, named after the run it reports (not after the next free number);
- `TEST_RUN_<n>_ANALYSIS.md`: its analysis, if one is written;
- the inputs and handoffs that run needed (briefs given to the arms, handoff notes, frozen commits);
- nothing that reveals the solution to an arm: the evaluator file stays in the case's root.

Raw data (transcripts, scripts, patches, logs) stays outside the repository, in `~/repositories/shinobu-test-runs/`, and the report links to it.
