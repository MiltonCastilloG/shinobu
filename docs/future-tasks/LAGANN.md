# Lagann v1 — Project & Skills Hub Design

Date: 2026-12-14
Status: **Design spec (ready for review)**
Related: [`SHINOBU_3.0_VISION.md`](SHINOBU_3.0_VISION.md)

---

## Purpose

**Lagann** is the standalone multi-project hub born out of the Shinobu 3.0 split. It owns the workspace/worktree/skills shell that previously lived inside Shinobu, leaving Shinobu free to become a pure, workspace-agnostic TDD specialist skill/agent.

Lagann v1 is intentionally minimal: a fresh git repository with a small, script-first Python CLI (`lagann.py`) and thin agent skills covering project installation, git worktree lifecycle (`create`, `ship`, `destroy`), `.code-workspace` generation, and cross-host skill syncing (Cursor, Claude Code, Antigravity).

**Explicit non-goals for v1:**
- No TDD workflow (`spec.md`, `log.md`, `scenarios.json`, `current-task/`, `docs/archive/`, `test:` blocks).
- No evaluation / benchmark harness (`evaluator.md`, probes, run reports, LLM judge) — keep evals outside Lagann so the hub stays lean and agents opened in `lagann.code-workspace` cannot read hidden rubrics.
- No `global-status.json` task registry or dashboard (worktrees are discovered directly from `git worktree list` and `worktrees/`).
- No top-level Lagann orchestrator agent.
- No always-on `CLAUDE.md`, `GEMINI.md`, or `.cursor/rules/*.mdc` instruction files — just a human-facing `README.md`.

---

## 1. Repository Layout & Configuration

```text
lagann/
├── README.md                     # Overview & quickstart (no CLAUDE.md / GEMINI.md)
├── lagann.py                     # Executable CLI entrypoint (python3 lagann.py <cmd>)
├── lagann/                       # Small Python package (stdlib + PyYAML only)
│   ├── __init__.py
│   ├── cli.py                    # Subcommand dispatch & JSON output
│   ├── registry.py               # Read/append lagann-workspace.yaml
│   ├── git_ops.py                # Git subprocess helpers & conflict detection
│   ├── workspace.py              # Regenerate lagann.code-workspace
│   ├── host_sync.py              # Symlink/render skills & agents to Cursor, Claude, Antigravity
│   └── commands/
│       ├── install_project.py
│       ├── create_worktree.py
│       ├── ship_worktree.py
│       └── destroy_worktree.py
├── runtime/                      # Canonical skills & agents synced to hosts
│   ├── skills/
│   │   ├── lagann/SKILL.md       # Single ~20-line skill wrapping lagann.py
│   │   └── conflict-resolution/SKILL.md
│   └── agents/                   # Empty initially; user-added agents synced automatically
├── docs/
│   └── tasks/                    # Deferred backlog items
├── tests/                        # Pytest smoke suite against throwaway local git repos
├── lagann-workspace.example.yaml # Committed template
├── lagann-workspace.yaml         # Local project registry (gitignored)
├── lagann.code-workspace         # Generated multi-root workspace (gitignored)
├── projects/                     # Cloned base checkouts (gitignored)
└── worktrees/                    # Active worktrees: worktrees/<project>-<slug> (gitignored)
```

### Registry (`lagann-workspace.yaml`)

Same shape as Shinobu's workspace registry, minus the `test:` block:

```yaml
version: 1

projects:
  lagann:
    path: .
    git:
      default_branch: main
      remote: origin
    copy: []
    post_create: []

  project-jung:
    url: https://github.com/MiltonCastilloG/project-jung.git
    path: projects/project-jung
    git:
      default_branch: dev
      remote: origin
    copy:
      - .env
      - .env.*
    post_create:
      - pnpm install --prefer-offline
```

Worktrees always live at `worktrees/<project>-<slug>` (single hyphen). Active worktrees are discovered via `git worktree list` and the `worktrees/` directory rather than a separate status file.

---

## 2. The `lagann` CLI & Core Operations

All subcommands run from the Lagann repository root, emit structured JSON to stdout (`{ "status": "ok" | "conflict" | "uncommitted" | "error", ... }`), and use standard exit codes:
- `0` — completed
- `2` — paused for human/agent action (merge conflict or uncommitted changes without `--message`)
- `1` — error

### `python3 lagann.py sync`
Bootstraps the workspace and syncs host adapters:
1. Verifies `git` and `PyYAML` are available.
2. Creates `projects/` and `worktrees/` if missing, and writes `lagann-workspace.yaml` from the default stub if absent.
3. Links `runtime/skills` and `runtime/agents` into `.cursor/`, `.claude/`, and `.agents/` (relative directory symlinks with copy fallback when symlinks are unavailable; renders `.agents/agents/*.md` frontmatter for Antigravity). Keep skills flat (`<skill-name>/SKILL.md`, no extra nesting) and never sync machine-specific `mcp.json` or secret configs.
4. Writes **no** `CLAUDE.md`, `GEMINI.md`, or `.cursor/rules/*.mdc`.
5. Regenerates `lagann.code-workspace` listing the hub root (`Lagann`) plus every git worktree under `worktrees/`.

### `python3 lagann.py install-project --url <git-url> [--name <name>]`
Clones a project and registers it:
1. Derives `name` from the URL (stripped of `.git`, lowercased) if omitted; validates `[a-z0-9-]+` and checks `name` is not already registered and `projects/<name>` does not exist.
2. Clones into `projects/<name>` and reads the default branch from `origin/HEAD` (falling back to the checked-out branch).
3. Detects package manager from lockfile (`pnpm-lock.yaml` → `pnpm install --prefer-offline`, `package-lock.json` → `npm install`, `yarn.lock` → `yarn install`, none → `[]`) and runs install once in the base checkout (for `pnpm`, priming the global store so worktree `post_create` stays fast and isolated without copying or symlinking `node_modules`).
4. Appends the project block as text to `lagann-workspace.yaml` (preserving existing comments) and re-parses to confirm valid YAML.
5. On any failure after clone, removes `projects/<name>` and restores the original `lagann-workspace.yaml` bytes.

### `python3 lagann.py create --project <name> --slug <slug> [--type feature|fix|chore|docs|refactor|test|perf]`
Creates an isolated worktree for a task:
1. Validates `<name>` exists in `lagann-workspace.yaml` and that `worktrees/<name>-<slug>` and branch `<type>/<slug>` do not already exist (default `--type`: `feature`).
2. Updates `<default_branch>` in the project's base checkout via `git pull` (records a warning rather than failing if pull cannot complete cleanly).
3. Runs `git worktree add -b <type>/<slug> <abs_worktree_path> <default_branch>` from the project's git root.
4. Copies each existing path listed in `copy:` from the base checkout into the worktree (skipping missing paths with warnings).
5. Runs each command in `post_create:` inside the new worktree.
6. Regenerates `lagann.code-workspace` and returns `{ "status": "ok", "worktree_path", "branch", "base_branch", "warnings" }`.

### `python3 lagann.py ship --worktree <project>-<slug> [--message "<msg>"]`
Deterministic, **resumable** integration of a finished worktree into its base branch. Re-running after resolving a conflict inspects git state and continues from where it stopped:
1. **Resolve & guard:** Resolves the worktree under `worktrees/`, its owning project in `lagann-workspace.yaml`, its branch, and `<base>`. Refuses if the branch is `<base>`, `main`, or `master`.
2. **Resume detection:**
   - If `MERGE_HEAD` exists in the worktree: if unmerged paths remain, exit `2` with `status: "conflict"`; if all conflicts are resolved and staged, run `git commit --no-edit` and continue to step 5.
   - If `MERGE_HEAD` exists in the base checkout and matches the feature tip: if unmerged paths remain, exit `2` with `status: "conflict"`; if resolved and staged, run `git commit --no-edit`, push `<base>`, and continue to step 6.
   - If `<remote>/<feature>` already equals the worktree `HEAD` and `<remote>/<base>` is already an ancestor of `HEAD`, skip steps 3–4 and continue at step 5.
3. **Commit:** If the worktree has uncommitted changes:
   - With `--message`: stages all changes and commits.
   - Without `--message`: exits `2` with `status: "uncommitted"` and the list of changed files so the caller can commit or re-run with `--message`.
4. **Merge base into worktree:** Runs `git fetch <remote>` and `git merge <remote>/<base>`. On conflict, leaves markers intact and exits `2` with `{ "status": "conflict", "repo": "<worktree_path>", "conflicted_files": [...] }`.
5. **Push & integrate:**
   - Pushes feature branch: `git push -u <remote> HEAD`.
   - In the base checkout (`projects/<name>`): runs `git fetch <remote>`, `git merge --ff-only <remote>/<base>`, `git merge --no-ff <feature>`, and `git push <remote> <base>`.
   - On conflict in the base checkout, leaves markers intact and exits `2` with `{ "status": "conflict", "repo": "<base_path>", "conflicted_files": [...] }`.
   - On any git refusal (e.g. dirty tracked file collision or non-fast-forward push), stops and returns git's stderr verbatim.
6. **Teardown:** Once `<remote>/<base>` contains `<feature>`, removes the worktree, runs `git worktree prune`, deletes the local feature branch (keeping the remote branch), and regenerates `lagann.code-workspace`.

### `python3 lagann.py destroy --worktree <project>-<slug> [--keep-remote]`
Destructively removes a worktree and its branches:
1. Resolves the worktree under `worktrees/`, its owning project, and its branch. Refuses if the path is outside `worktrees/` or the branch is the project's default branch (`<base>`, `main`, `master`).
2. Deletes `<remote>/<branch>` unless `--keep-remote` is passed or the remote branch does not exist.
3. Removes the worktree (`git worktree remove --force`), prunes, and deletes the local branch (`git branch -D`).
4. Regenerates `lagann.code-workspace`.
5. Each step skips targets that are already gone, so re-running finishes any partial cleanup.

---

## 3. Thin Skills & Conflict Resolution Flow

Lagann v1 ships **two** skills in `runtime/skills/`:

1. **`lagann` (`runtime/skills/lagann/SKILL.md`, ~20 lines):** Maps user intent to `python3 lagann.py <subcommand>`, derives `<type>/<slug>` for `create`, invokes `conflict-resolution` whenever `ship` exits `2` with `status: "conflict"` and re-runs `ship` afterward, and asks for explicit confirmation **only** before `destroy` (naming the worktree and remote branch deletion). Invoking `install-project`, `create`, or `ship` is treated as consent on its own. *(If `destroy` is later split into its own skill, set `disable-model-invocation: true` where supported so it is explicit-invocation only.)*
2. **`conflict-resolution` (`runtime/skills/conflict-resolution/SKILL.md`):** Carried over from Shinobu — inspects conflicted hunks, presents options to the user, and applies only the user's chosen resolution.

```text
python3 lagann.py ship --worktree <name>
        │
        ├── exit 0 ──▶ merged, pushed, worktree closed
        │
        └── exit 2 (conflict)
                │
                ▼
        conflict-resolution skill (user decides each hunk)
                │
                ▼
        git commit --no-edit ──▶ re-run lagann.py ship ──▶ resumes & finishes
```

Any additional personal or specialist skills/agents placed in `runtime/skills/` or `runtime/agents/` are picked up automatically by `python3 lagann.py sync`.

*(Open experiment for later: whether one ~20-line `lagann` skill performs better than 4 separate per-command skills. Because all logic lives in `lagann.py`, switching or A/B testing the skill surface later is trivial.)*

---

## 4. Safety Philosophy & Testing

### Guardrails: Disaster-Only, Zero Daily Friction
- **Keep:**
  - `destroy` refuses paths outside `worktrees/` and refuses default branches (`<base>`, `main`, `master`), and requires explicit user confirmation.
  - `ship` never resolves merge conflicts silently — it pauses and hands off to `conflict-resolution`.
  - `install-project` rolls back half-finished clones and YAML edits on failure.
  - `copy:` is for whitelisted untracked config files only (`.env`, `.env.*`) — never raw-copy or symlink `node_modules` across worktrees (avoids disk bloat, cross-worktree mutation, and `.gitignore` trailing-slash symlink traps).
  - No `git push --force`, `git reset --hard`, or `git clean` in any script.
- **Avoid:**
  - No heavy pre-flight refusal policies that block everyday workflows — rely on `git` itself to reject unsafe merges/pushes and surface git's actual error message.
  - No long walls of prohibitions in `lagann/SKILL.md`.

### Testing Strategy (`pytest`, Offline, Deterministic)
All tests run against throwaway local bare `origin.git` repos created in `tmp_path` (no network, no LLM calls):

| Test file | Coverage |
|---|---|
| `tests/test_sync.py` | Bootstrap dirs & stub registry, symlink + copy fallback for Cursor/Claude/Antigravity, `.code-workspace` generation, confirms no `CLAUDE.md`/`GEMINI.md`/`.mdc` written |
| `tests/test_install_project.py` | Clone, default branch detection, lockfile install selection, comment-preserving YAML append, collision refusal, full rollback on failure |
| `tests/test_create_worktree.py` | Worktree + branch creation, `copy:` with missing-file warnings, `post_create:` execution, `.code-workspace` update, duplicate refusal |
| `tests/test_ship_worktree.py` | Happy path (commit/merge/push/integrate/teardown), `uncommitted` exit `2` vs `--message`, conflict → resolve → resume in both worktree and base checkout, default-branch refusal |
| `tests/test_destroy_worktree.py` | Remote + local branch + worktree deletion, `--keep-remote`, idempotent re-run, refusal on default branch or path outside `worktrees/` |

---

## 5. Deferred Backlog (`docs/tasks/` in Lagann)

Items intentionally excluded from v1 — each should define a concrete testing strategy before being added:
1. **Global task/worktree dashboard** (lightweight replacement for `global-status.json`).
2. **Top-level Lagann orchestrator agent** (only if testing proves net value over direct skill invocation).
3. **User-global host sync (`lagann.py sync --global`)** and **external skill repo manifest** (e.g., pulling Shinobu 3.0 automatically into `~/.claude`, `~/.gemini`, `~/.cursor`).
4. **PR mode in `ship` (`--pr`)** *(priority if used on any branch-protected / PR-gated repo)* — push feature branch without merging into `<base>`.
5. **Skill granularity A/B** — compare the single ~20-line `lagann` skill vs. separate per-command skills.
