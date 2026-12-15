# Shinobu — next steps

Destination: [`SHINOBU.md`](SHINOBU.md). How it runs today: [`RUNTIME.md`](RUNTIME.md). Shinobu is a **separate repository**, forked with history from an earlier pipeline at a tagged baseline. `shinobu …` routes to the Shinobu agent.

Strategy: **Stage 1 settled the baseline. Stage 2 built Shinobu on the fork. Stage 3 is black sheep. Stage 4 is test and improve.**

---

## Why fork after the baseline

The evaluation needs independent implementations. A history-preserving fork copies the proven baseline once, then lets each repository change without hidden shared-code effects. There is no shared runtime package and no automatic cross-repository synchronization.

---

## Settled — do not reopen

| Topic | Decision |
| ----- | -------- |
| Invocation | Each repository is invoked by its own product name; here, `shinobu …`. No `--pipeline`. |
| Products | Independent repositories with shared Git history through the fork point. |
| Artifacts | Keep generic `status.json`, `scenarios.json`, `specs/`, and `global-status.json`; repository identity is the namespace. `subtasks/` was removed with the baseline tail (S2); `story.md` became `scenarios.json` (S2a). |
| Agents | Flat agent folder. Keep generic sheep names in each repository; the fork changed only the orchestrator selector to `shinobu`. |
| Runtime | Extract `workflow-runtime/` before the fork. `.cursor/` and `.claude/` are host adapters. |
| Spec | Unchanged. Already accepts free text / `task.original`. |
| Spec first | **Baseline Stage 1**, also what Shinobu's head is. One `scenario-maker`. |
| Scenario naming | One word at every level: step `scenarios`, `sheep-scenarios`, skill `scenario-maker`, file `current-task/scenarios.json`, key `artifacts.scenarios`. Each scenario is one plain Gherkin sentence (`Given … When … Then …`). |
| Cases | Spec → `scenarios.json`: an **ordered array** of scenario objects `{ id, scenario, done }`, `scenario` being one plain Gherkin sentence (`scenarios.v3`). A pipeline file, not test input: red copies each case into the task's test file (`cases` array + one loop, plain runner tests). No Gherkin runner. No product questions. |
| Split | Only when the `When` differs, or the sentence would exceed five outcomes from `Then` onwards. Functional scenarios: edge cases fold into one sentence; 2–5 per small task, rarely more than 8. |
| Consent | Once, before `sync`. Scenarios are shown, not approved. Red / green and the two final refactors run uninterrupted — no clock. |
| Red | Input = **one scenario case** packed by Shinobu. Success = fails right. Else error / hold. |
| Green | Input = worktree, `run_one`, `base_branch`; its material is the diff against the merge-base. Does not edit the test or `scenarios.json`. |
| Final refactors | **Serial, in this order:** `sheep-green-refactor` (implementation) on the post-loop diff, then `sheep-red-refactor` (tests) on the diff that leaves. Sequential so neither can mask the other's regression, and tests are tidied last against settled implementation. Each owns a file domain, settled at the S3b audit: implementation (plus unused-dependency removal) for green-refactor; test files (case strings fixed) and test support for red-refactor; generated and other shared files for neither. |
| Amend | Append as a **new** scenario object with `done: false`. Final refactors or the human catch duplication. |
| Cursor | `scenarios.json`. The **loop** packs the first `done: false` scenario into red; after green succeeds, the **same loop** sets `done: true` programmatically. Not green. The flip is in `loop.py`. Exit: none left. JSON so the loop script reads and flips without parsing Markdown. |
| Loop implementation | Plain in-repo script, invoked synchronously in the live session — not a background daemon, not a graph framework. |
| Test file | `test.test_file` in the registry, `{slug}` filled by `loop.py`. Red appends cases to it. No extra pointer. |
| Test runner | `black-sheep-test-setup` sets up a project's harness and writes its `test:` block. |
| Black sheep | `black-sheep-install-project`, `black-sheep-test-setup`, `black-sheep-cancel-worktree`. Parent-only; never a routing step. See [`SHINOBU.md`](SHINOBU.md#black-sheep). |
| Loop | red → green per unchecked scenario, then `sheep-green-refactor` → `sheep-red-refactor`, then review. |
| Review | Final verification, explicitly two jobs: full-suite **regression** check, and **scenario compliance** — every `done: true` scenario in `scenarios.json` actually satisfied. |
| Git tail | Inherited at fork, then independently maintained. |
| Lifecycle sheep | `sheep-start`, `sheep-status`, `sheep-close` are inherited unchanged, then independently maintained. Do not parameterize across repositories. |
| Ownership audit | Stage 1 removes same-repo namespacing work and records the fork boundary. Live map: [`OWNERSHIP.md`](OWNERSHIP.md). |

---

## Stage 1 — baseline (also Shinobu's head)

Done before the fork: spec first, scenarios as a transform of the spec, generic names, the `workflow-runtime/` extract. See [`tasks/tasks-done.md`](tasks/tasks-done.md). Map: [`OWNERSHIP.md`](OWNERSHIP.md).

---

## Stage 2 — fork, then Shinobu product

| Part | State |
| ---- | ----- |
| Fork and identity rename | Done in S1; see tasks-done. |
| Remove the baseline tail; `scenarios.json` | Done in S2, S2a; see tasks-done. |
| Red / green / refactor sheep; review hardening | Done in S3a–S3c; see tasks-done. |
| Loop, routing, status, orchestrator | Done in S4a–S4c; see tasks-done. Live chain: `start → spec → scenarios → red ⇄ green → green-refactor → red-refactor → review → acceptance → sync → archive → sync → integrate → close`. |
| Loop smokes (S5), docs (S7) | Done; see [`tasks/tasks-done.md`](tasks/tasks-done.md). Dogfood (S6) is tracked in [`tasks/tasks.md`](tasks/tasks.md). |

Dogfood on a project that already has a runner.

---

## Stage 3 — black sheep

Three black sheep, named by the owner (replacing the planned audit): install-project, test-setup, cancel-worktree. Design: [`2026-12-06-black-sheep-design.md`](future-tasks/2026-12-06-black-sheep-design.md). Jobs B1–B6: [`2026-12-07-black-sheep-plan.md`](tasks/2026-12-07-black-sheep-plan.md).

---

## Stage 4 — test and improve

Real-project evaluation and structural improvement of Shinobu, driven by recorded test runs in [`shinobu_test_runs/`](../shinobu_test_runs/).

- **Test Run 1 (`jung` 2.13 `patient-list-sort`, A/B vs direct session):** [`CASE_1_TEST_1.md`](../shinobu_test_runs/test-case-1/test_runs/case-1-test-1/CASE_1_TEST_1.md) · Analysis: [`CASE_1_TEST_1_ANALYSIS.md`](../shinobu_test_runs/test-case-1/test_runs/case-1-test-1/CASE_1_TEST_1_ANALYSIS.md)
- **Test Run 2 (`jung` 2.12 `analysis-queue-new`, full run to `main`):** [`CASE_1_TEST_2.md`](../shinobu_test_runs/test-case-1/test_runs/case-1-test-2/CASE_1_TEST_2.md) · Analysis: [`CASE_1_TEST_2_ANALYSIS.md`](../shinobu_test_runs/test-case-1/test_runs/case-1-test-2/CASE_1_TEST_2_ANALYSIS.md)
- **Next steps (one step per problem):** [`NEXT_STEPS.md`](../shinobu_test_runs/test-case-1/NEXT_STEPS.md)
- **Shinobu 2.0 (the outcome):** [`SHINOBU_2.0.md`](SHINOBU_2.0.md). 1.0 is frozen on the branch `shinobu-1.0`.

**Stage 4 completion criteria** (verified against Test Run 1 as the comparison baseline):

1. **Code quality improved** — equal or better than a direct session (intact API contracts, clean lint/typecheck with no suppressions, accessible UI, real entry-point tests, green `main` after merge, zero outside-agent rescue).
2. **Active time dropped by at least 50%** (target **75–90%**, from Test Run 1's ≈36 min down to ≤18 min minimum, ideally 3.6–9 min).
3. **Money use lower on the pipeline itself than in a non-pipeline run** (total pipeline spend < direct-session spend; Test Run 1 direct baseline: \$0.64 vs pipeline \$10.27).

---

## Still open

Nothing. Refactor scope was settled at the S3b audit (Final refactors row above). Black sheep membership was settled by the owner in Stage 3.

---

## Backlog vs this path

Live list: [`tasks/tasks.md`](tasks/tasks.md).

**Defer:** caller-owned output *shape* (all sheep); the multi-project workspace CLI ([archived plan](archive/plan-cli/PLAN.md)); AWS; evaluation harness/repository; quoting polish (optional → `scenario-format.md`).

**Stop:** Gherkin interview. One-repo/two-product runtime. Shared runtime package. Automatic cross-repository merges. Rebuilding check-gate. Jump-past-spec as the happy path.
