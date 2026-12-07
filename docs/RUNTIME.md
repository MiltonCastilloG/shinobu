# Shinobu runtime

How Shinobu runs today. Why it is shaped this way: [`SHINOBU.md`](SHINOBU.md). Diagrams: [`WORKFLOW-DIAGRAMS.md`](WORKFLOW-DIAGRAMS.md).

When this page and a source file disagree, the source file wins.

---

## What Shinobu does

Shinobu orchestrates; she never edits. She runs two scripts (`bootstrap-context.py`, `loop.py`), sends one sheep at a time via Task, and forwards each return to `sheep-status`. The only file she changes is `scenarios.json`, through `loop.py mark-done`.

Source: [`agents/shinobu.md`](../workflow-runtime/agents/shinobu.md). Tool limits: [`agent-permissions.json`](../.cursor/hooks/agent-permissions.json), enforced in Cursor by `.cursor/hooks/enforce-agent-tools.sh`.

## Three layers

| Layer | Path | Owns |
| ----- | ---- | ---- |
| Skill | `workflow-runtime/skills/<name>/` | How to do one job. No pipeline knowledge. |
| Sheep | `workflow-runtime/agents/sheep-*.md` | Runs one skill on the paths it was packed; returns JSON. Never spawns another sheep. |
| Shinobu | `workflow-runtime/agents/shinobu.md` + `skills/shinobu/routing.json` | Pipeline position, the paths each sheep gets, status forwarding. |

Skills vs agents: [`skills/README.md`](../workflow-runtime/skills/README.md).

## Pipeline

Step → sheep, next step and prompt contents live in [`routing.json`](../workflow-runtime/skills/shinobu/routing.json). The chain:

```text
start → spec → scenarios → red → green ─┬─ (a scenario not done) → red
                                        └─ (none left) → green-refactor → red-refactor → review
      → acceptance → sync → archive → sync → integrate → close → done
```

`sheep-status` runs after every sheep except `sheep-start` (its script already wrote the position) and `sheep-close` (it deletes the task folder).

After review, Shinobu relays the verdict. If changes are needed and the human approves, she jumps to `scenarios` to append a scenario, or to `spec` when the spec is wrong.

## Two consents

1. **Scenarios gate.** After `scenarios`, Shinobu renders each scenario as its id followed by its sentence (`<id> — Given … When … Then …`) and asks "build these?". This applies every time `scenarios` completes.
2. **Yes before `sync`** (the `acceptance` step).

Every other step spawns after a state card without waiting. Merge conflicts are not a consent step: the git sheep returns them as `open_questions` ([`conflict-resolution`](../workflow-runtime/skills/conflict-resolution/SKILL.md)).

## The loop

[`loop.py`](../workflow-runtime/skills/shinobu/scripts/loop.py) is the only source of `scenario`, `test_file`, `run_one`, `run_all` and `base_branch` (stdout shape: its docstring).

- Before `red`, `green`, `green-refactor`, `red-refactor` and `review`: `loop.py next --worktree <absolute path>`, then pack what `routing.json` lists for that step.
- After `green` with no `open_questions`: `loop.py mark-done --id <id>`, then `sheep-status --step green`. Routing picks `red` (a scenario remains) or `green-refactor`.
- `next` returns `"scenario": null` at `red`: Shinobu tells the human and stops.
- Crash between `mark-done` and the status write: recovered at `green` as `shinobu.md` describes (jump to `green-refactor`, or back to `red`).

## State

| File | Writer | Schema |
| ---- | ------ | ------ |
| `global-status.json` (workspace root) | `sheep-start`, `sheep-close` | [`global-status-format.md`](../workflow-runtime/skills/current-task-update/global-status-format.md) |
| `current-task/status.json` | `sheep-status` only | [`status-format.md`](../workflow-runtime/skills/current-task-update/status-format.md) |
| `current-task/scenarios.json` | `sheep-scenarios`; `done` flipped by `loop.py` | [`scenario-format.md`](../workflow-runtime/skills/scenario-maker/scenario-format.md) |
| `current-task/specs/<slug>.json` | `sheep-spec` | [`spec-format.md`](../workflow-runtime/skills/spec-maker/spec-format.md) |

`status.json` holds position (`current_step`, `next_step`), document pointers, `open_questions`, and `scope.base_branch` (written at start). `scenarios.json` is both the scenario list and the loop cursor. `current-task/` is gitignored in this repo; a managed project should ignore it too, or it shows up in the sheep's diffs. Only `docs/archive/<slug>/` reaches the target branch.

## Stop and ask

A sheep cannot reach the human. It returns `open_questions` instead; Shinobu puts them to the human and re-spawns the same sheep with the answers (for `spec`, with the same pause path). Non-empty `open_questions` holds `next_step` where it was.

## Modes

`update-status.py` takes `--mode normal` (routing picks `next_step`) or `--mode jump --step <target>` (sets `next_step` only; not for `start`, `close` or `done`). Both need a task.

## Harness failure

Scripts and their stdout contracts: `routing.json` → `harness_failure.scripts`. A crash or bad stdout sends `sheep-fallback`, which appends to `current-task/specs/errors.json`.

Not a harness failure: `written: false` from `update-status.py`, or `{"errors": [...]}` from `loop.py`. Those are input errors; `loop.py` errors go to the human as questions.

## Ad-hoc use

Outside the pipeline, the parent agent spawns one sheep directly, with no task and no status write. Packing rules: [`rules/shinobu-default.md`](../workflow-runtime/rules/shinobu-default.md). `sheep-start`, `sheep-close` and `sheep-status` stay Shinobu-only.

## Per-project test config

Each project in `shinobu-workspace.yaml` needs `test: {run_one, run_all, test_file}`; without it `loop.py next` returns input errors. `test_file` is a path template with `{slug}` (e.g. `tests/{slug}.test.tsx`): the task's test file, a `cases` array looped into plain tests named `<id>: Given …, when …, then …`. `run_one` takes `{test_file}` and `{case}`; `{case}` becomes the name regex `(^| )<id>: Given `, which selects one case. No Gherkin runner and no `.feature` files. Example and quoting notes: [`shinobu-workspace.example.yaml`](../shinobu-workspace.example.yaml).

## Dependencies

`git` and PyYAML. `python3 install.py` checks both and stops if either is missing.

## File map

| File | Role |
| ---- | ---- |
| `workflow-runtime/agents/shinobu.md` | Orchestrator |
| `workflow-runtime/skills/shinobu/routing.json` | Steps, sheep, prompts, return contract, harness scripts |
| `workflow-runtime/skills/shinobu/scripts/bootstrap-context.py` | Reads position every response |
| `workflow-runtime/skills/shinobu/scripts/loop.py` | Scenario cursor and test commands |
| `workflow-runtime/skills/current-task-update/scripts/update-status.py` | Only writer of `status.json` |
| `workflow-runtime/skills/start-task/scripts/create-worktree.py` | Worktree + opening status |
| `workflow-runtime/rules/shinobu-default.md` | Invocation + ad-hoc rule; `install.py` renders it to `.cursor/rules/` and `CLAUDE.md` |
| `workflow-runtime/skills/hook-contract/SKILL.md` | Registry/status resolution |
| `.cursor/hooks/agent-permissions.json` | Per-agent tool limits (Cursor) |
| `install.py` | Prerequisites, registry stub, host adapters |
