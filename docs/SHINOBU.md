# Shinobu

TDD pipeline, invoked by name: `shinobu …`. This repository was forked, with history, from an earlier pipeline at a tagged baseline.

How it runs today: [`RUNTIME.md`](RUNTIME.md). This page is the design rationale.

It inherited that baseline's mechanics: one sheep at a time, disk handoffs, caller-owned paths, `sheep-status` after every sheep except `sheep-start` and `sheep-close`, `normal` / `jump`, stop-and-ask. No exceptions: the two final refactor sheep are ordinary sequential steps like every other.

Stages: [`SHINOBU_NEXT_STEPS.md`](SHINOBU_NEXT_STEPS.md).

---

## Fork boundary

Saying **Shinobu** is the selector. There is no `--pipeline` flag and no pipeline field. The two repositories do not share a runtime or live files.

| Shinobu owns after the fork | Inherited baseline (independent copy) |
| --------------------------- | ----------------------------------- |
| `workflow-runtime/agents/shinobu.md` | Leaf sheep: spec, scenarios, review, sync, archive, integrate, fallback |
| Shinobu routing and bootstrap | Leaf skills: `spec-maker`, `scenario-maker`, review and git skills |
| `sheep-red`, `sheep-green`, `sheep-green-refactor`, `sheep-red-refactor` and their skills | Start/status/close sheep and scripts |
| Shinobu installer text, workspace/config/version names | `status.json`, `scenarios.json`, `specs/`, worktree/archive layout |

Repository identity is the namespace. Agents stay flat and retain ordinary names (`sheep-start`, `sheep-status`, `sheep-close`). Artifacts remain generic (`status.json`, `scenarios.json`, `specs/`). Product prefixes used only to avoid same-repo collisions are cancelled.

A worktree belongs to whichever repository created it.

---

## Sheep

### New

| Sheep | Input | Output |
| ----- | ----- | ------ |
| `sheep-red` | **One scenario case** (Shinobu packs it — one object from `scenarios.json`: id, scenario — the way it packs a spec path), plus the task's test-file path. Worktree as scope. | A new case in the test file's `cases` array + a run. Success: the test **fails right**. Anything else is an **error** (`open_questions`); the loop stops. |
| `sheep-green` | Worktree, `run_one`, `base_branch`. Material: the diff (uncommitted tree after red). | Smallest change that makes the failing test pass. Does not edit the test. Does not touch `scenarios.json`. |
| `sheep-green-refactor` | Worktree, `run_all`, `base_branch`. Material: the post-loop diff. Runs **first**. | Revises implementation only: simplify, remove duplication, and improve implementation abstractions without changing behavior. Write domain: implementation, plus deleting unused dependencies from the manifest. |
| `sheep-red-refactor` | Worktree, `run_all`, `base_branch`. Material: the diff after `sheep-green-refactor`. Runs **second**. | Revises tests only: simplify, remove duplication, and improve test abstractions without changing any case's meaning. Write domain: test files (case strings fixed) and test support. |

Existing step-definition files are just code in the worktree. Red finds them the way it finds any other source — it does not need a pointer. Shinobu's job is to pack the **next scenario** into red, not to teach red where steps live.

### Modified

| Sheep | Change |
| ----- | ------ |
| `sheep-review` | Final verification, and explicitly two jobs: (1) **regressions** — run the whole suite, not just this task's scenarios, and report anything that broke; (2) **scenario compliance** — every `done: true` scenario in `scenarios.json` is actually satisfied by the implementation. A refactor that quietly changed behaviour is the failure this step exists to catch. |
| `sheep-scenarios` | Reads the **spec**. Writes `current-task/scenarios.json`: an **ordered array of scenarios**, each `{ id, scenario, done: false }` where `scenario` is one plain Gherkin sentence (`Given … When … Then …`), ordered by dependency. Scenarios are functional — driven through what the product exposes, one per user-visible behaviour with its edge cases folded in. Split only when the `When` differs or the sentence would exceed **five outcomes from `Then` onwards**. Amend appends a new object. **No product questions** — incomplete spec → Shinobu sends `sheep-spec` again. |

### Inherited leaf sheep

`sheep-spec`, `sheep-scenarios`, `sheep-review`, `sheep-sync`, `sheep-archive`, `sheep-integrate`, `sheep-fallback`.

`sheep-spec` is unchanged. It already accepts free text / `task.original`.

### Lifecycle inherited at fork

Start, status, and close retain the generic names `sheep-start`, `sheep-status`, and `sheep-close`. They are copied with the repository, then maintained independently. Shinobu rewrote product-facing routing, bootstrap and configuration and depends on no outside runtime.

### Removed at the fork

`sheep-subtask`, `sheep-execute`, `subtask-maker`, `execute-plan`, `validation` — the baseline's tail. Deleted in S2.

---

## Questions live on spec

`sheep-spec` already stops on vague outcome, unclear scope, competing interpretations, and design forks (`spec-maker` Step 2). `sheep-scenarios` does not ask. The orchestrator does not interview at the scenarios step.

---

## Scenario list (the cursor)

`sheep-scenarios` writes `current-task/scenarios.json`: an ordered array of scenario objects, each with a stable `id`, one `scenario` sentence (`Given … When … Then …`), and `done: false`. Array order is dependency order. That file **is** the cursor. No extra field on status.

JSON, not Markdown, because the loop is a script: "first scenario with `done: false`" is a one-line lookup, marking done is a boolean flip rather than a line edit, and red receives one object instead of a parsed Markdown block. The spec is already JSON; `scenarios.json` now matches it. Shinobu renders the scenarios in chat at the human gate, so the human never reads the JSON raw.

- The **loop** (Shinobu, programmatically — not a sheep) picks the first `done: false` scenario and packs that object into red.
- After green returns success, the **same loop** sets that scenario's `done` to `true`. Green never edits `scenarios.json`. The flip is done by `loop.py` (`run`, or `mark-done` by hand).
- **Exit:** no `done: false` left → `sheep-green-refactor`, then `sheep-red-refactor`.
- Amend appends a new object with `done: false`. The loop will pick it up; earlier `done: true` entries stay done and are never rewritten.
- **Runs where:** a plain in-repo script (`loop.py run`) that starts red and green through the invoking host's headless CLI (`--host claude|cursor|agy`) — not a daemon, not a queue, not a graph framework (e.g. LangGraph). Shinobu makes one call and hears back when the loop ends or a sheep asks.

`status.json` still holds `current_step` / `next_step` / artifact pointers / `open_questions`. It does not store which scenario is next — `scenarios.json` does.

---

## Loop runs uninterrupted

After showing the scenarios, Shinobu runs red → green for every remaining scenario, then `sheep-green-refactor`, then `sheep-red-refactor`, then review, **without asking and without a timer**.

Red and green each work on **this scenario only**, with up to 3 runs to fix their own work, then return (`task: false`). A case that already passes is a normal return, not a stop. `open_questions` stops only when a sheep cannot continue. The user is not polled between them.

The two refactor sheep run **one after the other**: `sheep-green-refactor` on the post-loop diff, then `sheep-red-refactor` on the diff that leaves. Sequential on purpose — refactoring implementation and tests at the same time lets one mask the other's regression, and the order means tests are tidied last, against implementation that has already settled. Each is an ordinary step with its own `sheep-status` after it. Each still owns a file domain and leaves the other's files alone; the boundaries are stated in each refactor skill's Write domain section.

---

## Order

`sheep-status` runs after every sheep except `sheep-start` and `sheep-close`, and writes `status.json`. Red and green get the same write from `loop.py run`, which calls the same `update-status.py`.

1. `sheep-start`
2. `sheep-spec` → `specs/`
3. `sheep-scenarios` → `scenarios.json` scenario list
4. **Show the scenarios** (no consent; shown again whenever `scenarios` re-runs), then the loop until every scenario is done:
   1. `sheep-red` — packed first `done: false` scenario
   2. `sheep-green` — diff
   3. loop sets that scenario `done: true` (programmatic; not a sheep)
5. `sheep-green-refactor` — post-loop diff; implementation domain only
6. `sheep-red-refactor` — the diff after step 5; test domain only
7. `sheep-review` — regressions (full suite) + every `done: true` scenario actually satisfied
8. **Human gate** — user sees the uncommitted changes, then git tail
9. Git tail:
   1. `sheep-sync`
   2. `sheep-archive`
   3. `sheep-sync`
   4. `sheep-integrate`
   5. `sheep-close`

One consent only: the yes before `sync`. Other stops are questions, not consents: a review verdict that needs changes, merge conflicts, and any sheep's `open_questions`. Nothing in the loop or the refactor steps asks or commits.

When something is wrong, jump to `scenarios` and **append** a new scenario. If the spec is wrong, jump to spec.

---

## Red is binary

One success: the test **fails right**. Pass on arrival, broken setup, or wrong failure → `open_questions`, loop held. User and Shinobu look at it; red is re-spawned with the same scenario. Errors should be rare.

---

## Black sheep

Sheep work for the pipeline. **Black sheep** (`black-sheep-*`) work *for* it but are not *part* of it: they prepare or repair the ground the pipeline runs on. They are the inverse of the lifecycle sheep: those are Shinobu-only, black sheep are parent-only. Only the parent agent spawns one, when the user asks; Shinobu never does and no black sheep is a routing step. They keep the sheep contract (`open_questions`, `summary`, stop-and-ask) and never write `status.json`. Cancel and install need an explicit yes naming the side effect first.

| Black sheep | Does | Canon |
| ----------- | ---- | ----- |
| `black-sheep-install-project` | Adds a project: clone into `projects/<name>`, install once, append its registry entry (no `test:` block). | [`install-project`](../workflow-runtime/skills/install-project/SKILL.md) |
| `black-sheep-test-setup` | Gives a registered project a standalone test harness and writes its `test:` block. Project changes left uncommitted. | [`test-setup`](../workflow-runtime/skills/test-setup/SKILL.md) |
| `black-sheep-cancel-worktree` | Destroys an ongoing task with no archive or record: remote and local branch, worktree, registry entry. | [`cancel-task`](../workflow-runtime/skills/cancel-task/SKILL.md) |

A new project goes install → test-setup → `shinobu start`. Design: [`2026-12-06-black-sheep-design.md`](future-tasks/2026-12-06-black-sheep-design.md).
