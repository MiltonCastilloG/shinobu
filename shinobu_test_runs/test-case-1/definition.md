# Test case 1: jung 2.12 `analysis-queue`

What has been done so far, and how it was set up and judged. The reports in [`test_runs/`](test_runs/) hold the evidence, and [`overview.md`](overview.md) holds the numbers. Nothing here is new analysis: it is collected from the reports and their handoffs, and each line names where.

**Mixed-in run.** Test Run 1 was a *different* task (jung 2.13 `patient-list-sort`). It sits in this folder because the user wanted everything done so far in one place. It is not comparable with the 2.12 runs, and [`overview.md`](overview.md) keeps its numbers in a separate table.

| Run | Task | Arms | Report |
|---|---|---|---|
| Test Run 1 | **2.13 patient-list-sort (other task)** | Direct, Shinobu 1.0 | [`case-1-test-1/CASE_1_TEST_1.md`](test_runs/case-1-test-1/CASE_1_TEST_1.md) |
| Test Run 2 | 2.12 analysis-queue (as `analysis-queue-new`) | Shinobu 1.0 only, to `main` | [`case-1-test-2/CASE_1_TEST_2.md`](test_runs/case-1-test-2/CASE_1_TEST_2.md) |
| Test Run 3 | 2.12 analysis-queue | Direct, A (merged), B (split), Shinobu 2.0 | [`case-1-test-3/CASE_1_TEST_3.md`](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| Test Run 4 | 2.12 analysis-queue | B only, Shinobu 2.0 with fewer scenarios and no mid-run questions | [`case-1-test-4/CASE_1_TEST_4.md`](test_runs/case-1-test-4/CASE_1_TEST_4.md) |

## 1. The task

jung `docs/TASKS_02.md:51` (2.12), as quoted in [Test Run 3](test_runs/case-1-test-3/CASE_1_TEST_3.md):

> **analysis-queue** — every LLM analysis (upload, Inbox, and booked sessions from 0.3) runs through one in-process background queue, one at a time, so Jung stays under API rate limits and never analyzes the same session twice. Only sessions with a patient are queued; a session without one is refused. Upload and Inbox assignment return as soon as the session is queued: upload drops the blocking "Uploading…" and shows "Uploaded! Your analysis will be ready in a few minutes", so the user can leave the page. **Crash recovery:** on startup and on each sync run, sessions with a patient left at `pending` (e.g. Jung stopped mid-analysis) are queued again. `failed` sessions are never retried automatically: a backend endpoint re-queues one (refused without a patient or when the status is not `failed`); the UI calls it from a **Retry** button on any failed session's card, and it can be called by hand.

Size, measured on the three 2.12 builds of Test Run 3 and on Test Run 4's B: about 210–260 added lines of feature code, 8–10 files. Existing tests broke in volume: Test Run 4's B changed 15 existing test files and 2 helpers to wait for the queue ([Test Run 4 §3.3](test_runs/case-1-test-4/CASE_1_TEST_4.md)).

## 2. Base commits and branches

| Run | Base | Branch or checkout used |
|---|---|---|
| Test Run 1 | A: jung `main`. B: `94e55df` | A on `main` (`0937846`, `871fab5`); B on `feature/patient-list-sort` (`5e71dc2`) |
| Test Run 2 | `b3f8449` | `feature/analysis-queue-new` (`a61c9ac`), merged as `1d3550c` |
| Test Run 3 | `5535804` | `tr3/base-direct`, `tr3/base-a`, `tr3/base-b` (all on origin). Clones `~/repositories/jung-tr3-direct`, `projects/jung-tr3-a`, `projects/jung-tr3-b`. |
| Test Run 4 | `e9c45f5` = `5535804` plus a "known traps" `CLAUDE.md` and a `biome.json` fix | `tr4/base-b` and `tr4/base-gate` (on origin). Clone `projects/jung-tr4-b`. The gate branch was never used. |

Sources: [Test Run 1 §2](test_runs/case-1-test-1/CASE_1_TEST_1.md), [Test Run 2 §2](test_runs/case-1-test-2/CASE_1_TEST_2.md), [Test Run 3 §2](test_runs/case-1-test-3/CASE_1_TEST_3.md), [Test Run 4 §2](test_runs/case-1-test-4/CASE_1_TEST_4.md). The registry entries `jung-tr3-a`, `jung-tr3-b` and `jung-tr4-b` are in `shinobu-workspace.yaml` (not tracked).

## 3. Arms

| Arm | What it is | Used in |
|---|---|---|
| Direct | One plain Claude Code session | Test Run 1 (as "A"), Test Run 3 |
| Shinobu 1.0 | The pipeline before 2.0 | Test Runs 1 and 2 (as "B" in Test Run 1) |
| A (merged) | Shinobu 2.0, one build sheep | Test Run 3 |
| B (split) | Shinobu 2.0, separate red, green and refactor sheep | Test Run 3, Test Run 4 |
| Gate (direct plus a green-checks rule) | Planned for Test Run 4, skipped by the user | – |

Model: `claude-sonnet-5-5` in every arm. Permissions in Test Runs 3 and 4: bypass, except Test Run 3's Direct, which ran in `auto`. Test Run 4's B ran with Shinobu at `23e1b42` and was handed a finished Spec and Design ([`inputs/2.12-plan.md`](test_runs/case-1-test-4/inputs/2.12-plan.md)).

## 4. How each run was started

Opening messages, as quoted in the reports and handoffs.

| Run and arm | Message |
|---|---|
| Test Run 1, Direct | "do task 2.13 on main, no worktree, just add a button to change from name to session date" |
| Test Run 1, Shinobu | "Shinobu, do task 2.13 … go ahead if no questions until gherkin scenarios, if not ask questions but all permitted" |
| Test Run 2, Shinobu | "Shinobu in project jung, pull from main and start task 2.12, ignore previous implementation, you can call this task 2.12-new" |
| Test Run 3, Direct | "Do task 2.12 (docs/TASKS_02.md line 51) on tr3/base-direct. Commit and push when done." |
| Test Run 3, A | `shinobu start jung-tr3-a 2.12 analysis-queue-tr3a merged`, plus "Ignore any other ongoing or past implementation … use only projects/jung-tr3-a and its worktree" |
| Test Run 3, B | The same for `jung-tr3-b`, slug `analysis-queue-tr3b`, no `merged` |
| Test Run 4, B | `shinobu start jung-tr4-b 2.12 analysis-queue-tr4b`, plus the instruction to copy the plan from `inputs/2.12-plan.md` word for word and write only the Scenarios; full text in [`case-1-test-4/2026-12-10-test-run-4-build-handoff.md`](test_runs/case-1-test-4/2026-12-10-test-run-4-build-handoff.md) (Step 5) |

Rules held in Test Runs 3 and 4: one session per arm, one after the other, answer only what Shinobu asks, and stop Shinobu at `review: pass` without `sync` (so the worktree keeps the only copy of the code).

## 5. How each run was judged

| Measure | Method | Source |
|---|---|---|
| Cost | Tokens summed once per `message.id`, at Sonnet 5.5 list prices, checked by an independent sum | [Test Run 3 §4.2](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| Active time | `test-run` skill's `measure.py`: user message to last entry of the turn, minus `AskUserQuestion` waits and idle gaps | [Test Run 3 §4.1](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| Stops | Every point where the run waited for the user, with who stopped, whether the rules allowed it, and whether it was avoidable | [Test Run 3 §4.3](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| Suites | `pnpm test:all` twice, `pnpm check`, `pnpm typecheck`, in a scratch clone outside any folder named `worktrees` | [Test Run 3 §8](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| Deliberate breaks | 15 changes made one at a time to the finished code, each run against the arm's own suites: queue runs in parallel; a session analysed twice; no re-check when a job starts; a session without a patient accepted; sync no longer recovers; startup no longer recovers; retry accepts a non-failed session; retry accepts no patient; retry never queues; upload waits for the analysis; assign never queues; no "Uploaded!" message; no Retry button; polling removed; "Uploading…" put back | [Test Run 3 §3.3](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| Probes | 19 through the real routes and the UI with a stubbed model | [Test Run 3 §3.1](test_runs/case-1-test-3/CASE_1_TEST_3.md), [Test Run 4 §3.2](test_runs/case-1-test-4/CASE_1_TEST_4.md) |
| Cross-tests | Each arm's new tests run against the other arms' code, with an adapter where a path or name differs | [Test Run 3 §3.3](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| The owner's bar | "Shinobu must not cost more than doing the work directly, and must match direct quality" | [Test Run 3 §1](test_runs/case-1-test-3/CASE_1_TEST_3.md) |
| Stage 4 criteria | Quality at least direct and no rescue; active time at most 18 min (target 3.6–9); cost below direct | [`NEXT_STEPS.md`](NEXT_STEPS.md) |

Scripts, logs, patches and transcripts: `~/repositories/shinobu-test-runs/tr3/` and `tr4/` (outside the repository). That folder holds only `tr3` and `tr4`.

## 6. Known limits of the whole case

- n = 1 per arm. The size of a gap such as TR3 B to TR4 B (18%) could be run-to-run variation.
- Test Run 4's B had a finished plan and a traps note that Test Run 3's arms lacked. Direct, A and the old B in comparisons come from Test Run 3.
- Shipping was never measured after Test Run 2. Test Run 3 and 4 stopped at `review: pass`.
- Judges differ, as far as the handoffs say: Test Run 3 was judged by Claude Opus; Test Run 4's data was gathered by Sonnet 5.5 and judged by a Claude Opus 5.5 session ([handoff](test_runs/case-1-test-4/2026-12-11-review-test-run-4-handoff.md)). The reports for Test Runs 1 and 2 do not name their judge. Costs, test results and break counts are comparable across runs; quality judgments are less so.
- The user's verdicts: Test Run 1 "a fail"; Test Run 2 "a fail on everything"; Test Run 3 "a big improvement from test run 1 and 2"; Test Run 4 "Keep improving B".
