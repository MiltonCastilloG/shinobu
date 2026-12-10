# Shinobu

**Shinobu is a good dog.**

Workflow for Cursor, Claude Code, and Antigravity. Shinobu orchestrates the current-task pipeline (start → close) in project-local worktrees with JSON handoffs on disk. How it runs: [`docs/RUNTIME.md`](docs/RUNTIME.md).

> **Shinobu 2.0 is being built on `main`.** Plan: [`docs/SHINOBU_2.0.md`](docs/SHINOBU_2.0.md): a flat Shinobu, fewer sheep, and no `loop.py`. Parts of this README still describe 1.0 until 2.0 lands.
>
> **Shinobu 1.0**, the version Test Runs 1 and 2 measured, lives on the branch **`shinobu-1.0`**. To work with it:
>
> ```bash
> git worktree add worktrees/shinobu-1.0 shinobu-1.0
> ```

---

## What you get

| Component | Location | Role |
| --------- | -------- | ---- |
| Orchestrator | `workflow-runtime/agents/shinobu.md` + `workflow-runtime/skills/shinobu/routing.json` | Conductor; never edits source — writes only via sheep and `loop.py`; routes from disk; sends sheep via Task in isolated context |
| Sheep | `workflow-runtime/agents/sheep-*.md` | Workflow binding — load disk inputs, invoke skills (Shinobu on the pipeline; direct spawn for ad-hoc) |
| Black sheep | `workflow-runtime/agents/black-sheep-*.md` | Outside the pipeline, parent-only: install a project, set up its tests, cancel a task. See [`docs/SHINOBU.md`](docs/SHINOBU.md#black-sheep) |
| Skills | `workflow-runtime/skills/<name>/` | Pure functionality — how to perform one job; artifact schemas |
| Skill index | `workflow-runtime/skills/README.md` | Skills vs agents rules and exceptions |

Ad-hoc work outside the pipeline: Task-spawn the sheep directly with instructions and an output path (default `docs/adhoc/`), or attach the skill (e.g. `spec-maker`, `scenario-maker`, `conflict-resolution`) to do the work inline. No task, worktree, or status write is involved. `sheep-start`, `sheep-close`, and `sheep-status` stay Shinobu-only.

### Three layers

```text
Shinobu (workflow-runtime/agents/shinobu.md + routing.json)
  └─ sends sheep (child loads workflow-runtime/agents/sheep-*.md)
       └─ loads current-task/* from disk
       └─ follows skill (workflow-runtime/skills/<name>/SKILL.md)
       └─ returns compact JSON → Shinobu → sheep-status
```

Leaf skills are **portable** — no `status.json`, no pipeline step names, no “spawn X next”. Sheep own auto-load paths and Shinobu handoff expectations.

Scripts Shinobu runs (`bootstrap-context.py`, `loop.py`, `update-status.py` via `sheep-status`) and their failure handling: [`docs/RUNTIME.md`](docs/RUNTIME.md).

---

## Quick start

### 1. Clone and install

```bash
git clone <repo-url> shinobu
cd shinobu
python3 install.py
```

This writes a minimal `shinobu-workspace.yaml` (shinobu-only registry), ensures `worktrees/` exists, verifies committed `.cursor/agents` and `.cursor/skills` symlinks into `workflow-runtime/`, and installs the Claude Code (`.claude/` links + `CLAUDE.md`) and Antigravity (`.agents/skills` link, generated `.agents/agents/*.md`, + `GEMINI.md`) adapters. Open the repo in Cursor, Claude Code, or Antigravity. Claude Code does not replicate Cursor hooks; Antigravity enforces per-agent tool limits natively via generated `.agents/agents/*.md` frontmatter. For multi-project workspaces, managed clones live under `projects/<name>/` (see [`shinobu-workspace.example.yaml`](shinobu-workspace.example.yaml)). How to edit the runtime: [Editing the runtime](#editing-the-runtime).

### 2. Open the repo

Open the cloned repository folder in Cursor, Claude Code, or Antigravity.

### 3. Turn on bypass permissions (recommended)

**Shinobu is designed to run with permission prompts bypassed.** Otherwise a prompt or a denial can stop a sheep mid-step. Choose the mode before you start; sheep inherit it from the main session.

- **Claude Code desktop:** turn on **Settings > Claude Code > Allow bypass permissions mode**, then pick **Bypass permissions** under the message box.
- **Claude Code CLI:** `claude --permission-mode bypassPermissions`
- **Antigravity CLI:** `agy --dangerously-skip-permissions`

Shinobu never changes your permission settings; this is your choice. Deny and ask rules still apply in Claude Code, so remove any that block the pipeline.

> **Know the risk.** In bypass, agents run commands on your machine without asking, and a worktree is not a sandbox. Claude Code's docs recommend bypass only in a container or VM. Wherever you run it, back up real data and keep production credentials out of reach.

### 4. Run with Shinobu

Address Shinobu by name:

```text
shinobu start my-task
shinobu continue
```

The parent agent Task-spawns the `shinobu` subagent (see `.cursor/rules/shinobu-default.mdc`, generated from `workflow-runtime/rules/shinobu-default.md`). Shinobu sends sheep (`sheep-start`, `sheep-spec`, `sheep-scenarios`, `sheep-red`, `sheep-green`, `sheep-green-refactor`, `sheep-red-refactor`, `sheep-review`, …) and, after every sheep except start and close, `sheep-status` to update `current-task/status.json`. Red and green are started by `loop.py run --host <claude|cursor|agy>` through the invoking host's headless CLI, which writes their status itself.

She asks for one yes: before `sync`. After `scenarios` she shows them and goes straight on; you can interrupt at any time. Every other step runs after a state card. Merge conflicts come back as questions.

---

## Editing the runtime

One real copy; all hosts read it through shortcuts or generated adapters.

```text
workflow-runtime/agents/   ← edit here
workflow-runtime/skills/   ← edit here
workflow-runtime/rules/    ← edit here

.cursor/agents, .cursor/skills   → symlinks (committed)
.claude/agents, .claude/skills   → symlinks (install.py)
.agents/skills                   → symlink  (install.py)
.agents/agents/*.md              → generated with Antigravity tool grants (install.py)
```

Skill edits are visible to Cursor, Claude, and Antigravity the moment you save. Agent edits are visible immediately to Cursor and Claude; re-run `python3 install.py` to refresh `.agents/agents/*.md` for Antigravity.

**Generated files — the invocation rule (and Antigravity agent frontmatter):**

```text
workflow-runtime/rules/shinobu-default.md
  → python3 install.py   writes .cursor/rules/shinobu-default.mdc (committed),
                         CLAUDE.md (gitignored), and GEMINI.md (gitignored)
workflow-runtime/agents/*.md
  → python3 install.py   writes .agents/agents/*.md (gitignored)
```

After editing the rule (or an agent file, for Antigravity), run `python3 install.py` and commit the refreshed `.mdc`.
If you forget, `python3 test.py` fails on `rule_drift`.

**Never edit through `.cursor/`, `.claude/`, or `.agents/`.** Some editors save by
write-temp-then-rename, which turns a symlink into a real folder. If a link
breaks, re-run `python3 install.py`; it self-repairs. CI runs the installer
and the smokes on every push.

---

## Pipeline

```
start → spec → scenarios → red → green ─┬─ (a done:false scenario remains) → red
                                        └─ (none remain) → green-refactor → red-refactor → review → acceptance → sync → archive → sync → integrate → close
```

Post-review routing comes from the review sheep's return `summary`, not from a file on disk:

| Verdict | Next |
| ------- | ---- |
| changes required | Shinobu relays the verdict; with approval, jumps to `scenarios` to append a scenario (or to `spec` when the spec is wrong) |
| ready | Shinobu `acceptance` checkpoint — sync blocked until user accepts |
| blocked | Shinobu asks user |

Shinobu-only step: `acceptance`.

`sheep-start` / `sheep-close` own `global-status.json` (`black-sheep-cancel-worktree` also removes entries); `sheep-status` owns per-task `status.json`.

What each sheep is packed with: `routing.json` `steps.<step>.prompt`.

| Step | Sheep | Primary output |
| ---- | ----- | -------------- |
| Setup | `sheep-start` | worktree + `global-status.json` entry |
| Spec | `sheep-spec` | `current-task/specs/<slug>.json` |
| Scenarios | `sheep-scenarios` | `current-task/scenarios.json` (ordered one-sentence Given … When … Then … scenarios) |
| Red | `sheep-red` | failing test (uncommitted diff); no handoff file |
| Green | `sheep-green` | implementation (uncommitted diff); loops back to `red` while a scenario remains, else continues |
| Green refactor | `sheep-green-refactor` | simplified implementation (uncommitted diff); no handoff file |
| Red refactor | `sheep-red-refactor` | simplified test side (uncommitted diff); no handoff file |
| Review | `sheep-review` | no file — verdict in the return `summary` |
| Sync / archive / integrate | `sheep-sync`, `sheep-archive`, `sheep-integrate` | git side effects; `docs/archive/<slug>/` from archive only |
| Close | `sheep-close` | worktree deleted; unregister `global-status.json` |

---

## State on disk

```text
global-status.json                         # workspace root; sheep-start / sheep-close only
  tasks[<id>].status_path → current-task/status.json

worktrees/<path>/current-task/
  status.json                              # sheep-status only
  scenarios.json
  specs/<slug>.json
```

Operational steps write no handoff files. Position plus these document artifacts is the whole record.

Writer schemas: `workflow-runtime/skills/current-task-update/status-format.md`, `global-status-format.md`. Shinobu reads the writer schemas; other readers use slim `status-read.md` / `global-status-read.md`.

---

## Layout

```text
shinobu/
├── README.md
├── install.py / install_common.py
├── workflow-runtime/          # canonical host-neutral runtime
│   ├── agents/                # shinobu + sheep (flat)
│   ├── skills/                # pure functionality + README.md
│   └── rules/                 # shinobu-default.md (no host frontmatter)
├── docs/
│   ├── SHINOBU.md             # design rationale
│   ├── RUNTIME.md             # how it runs
│   ├── WORKFLOW-DIAGRAMS.md
│   ├── OWNERSHIP.md
│   ├── SHINOBU_NEXT_STEPS.md
│   ├── tasks/                 # backlog + designs
│   └── archive/<slug>/        # history
├── worktrees/                 # task worktrees (gitignored)
├── shinobu-workspace.yaml     # registry (gitignored; see .example.yaml)
├── .cursor/                   # Cursor host adapter
│   ├── agents -> ../workflow-runtime/agents
│   ├── skills -> ../workflow-runtime/skills
│   ├── rules/                 # committed shinobu-default.mdc (from canonical rule)
│   ├── hooks/
│   └── permissions.json
├── .claude/                   # Claude host adapter (generated, gitignored)
│   ├── agents -> ../workflow-runtime/agents
│   └── skills -> ../workflow-runtime/skills
└── .agents/                   # Antigravity host adapter (generated, gitignored)
    ├── agents/*.md            # generated from workflow-runtime/agents with tool grants
    └── skills -> ../workflow-runtime/skills
```

Design rationale: [`docs/SHINOBU.md`](docs/SHINOBU.md). How it runs: [`docs/RUNTIME.md`](docs/RUNTIME.md). Diagrams: [`docs/WORKFLOW-DIAGRAMS.md`](docs/WORKFLOW-DIAGRAMS.md). Workspace registry: [`shinobu-workspace.example.yaml`](shinobu-workspace.example.yaml). Backlog: [`docs/tasks/tasks.md`](docs/tasks/tasks.md). Ownership / fork map: [`docs/OWNERSHIP.md`](docs/OWNERSHIP.md).
