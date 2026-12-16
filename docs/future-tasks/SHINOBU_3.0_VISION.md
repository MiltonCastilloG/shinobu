# Shinobu 3.0 Vision: Splitting into Three Lean Projects

Date: 2026-12-14 (updated 2026-12-16)  
Status: **architectural vision** (forward-looking, non-binding — not a build plan).  
Related: [`SHINOBU_HYPOTHESIS.md`](SHINOBU_HYPOTHESIS.md) (experimental TDD hypotheses H1–H4) · [`LAGANN.md`](LAGANN.md) (Lagann v1 hub design spec) · [`SAMSARA.md`](SAMSARA.md) (Samsara eval harness vision) · Current baseline: **Shinobu 2.3** (evolved from [`SHINOBU_2.0.md`](../SHINOBU_2.0.md) through TR10).

---

## Why This Is Separate from `SHINOBU_HYPOTHESIS.md`

`SHINOBU_HYPOTHESIS.md` tracks **falsifiable TDD experiments** (H1–H4) aimed at proving the TDD loop beats a Direct session on **quality, token cost, and active time**.

This document describes an **architectural transformation (Shinobu 3.0)**: untangling three orthogonal responsibilities that grew up in the same repository — **a TDD quality workflow**, **a multi-repo skills/worktree hub**, and **an evaluation/benchmark harness** — and splitting them into three focused, leaner projects.

---

## The Problem in 1.0 / 2.x

Shinobu currently bolts two different products together:

1. **A multi-repo workspace manager / hub** (`projects/<name>`, `shinobu-workspace.yaml`, `global-status.json`, `create-worktree.py`, `black-sheep-install-project`, `black-sheep-cancel-worktree`, `install.py` rendering `CLAUDE.md` / `GEMINI.md` / `.cursor/rules/`, and `sheep-ship` merging back into `projects/<name>`).
2. **A TDD quality workflow** (`plan → red → green → refactor → review`, with independent roles and deterministic test gates).

Coupling the TDD workflow to mandatory `git worktree` creation (1 task = 1 worktree) and the hub layout constrains Shinobu:

- **Infra & onboarding tax:** Every repo must be cloned into `projects/` and wired with `copy:` (`.env*`, `node_modules`) and `post_create:` (`pnpm install`) hooks before Shinobu can run.
- **Worktrees isolate *code*, not *environments*:** Untracked configs, dependencies, dev-server ports, local DBs, build caches, and IDE/LSP indexes still collide or break across worktrees (e.g., `biome.json` / `pnpm check` path failures in TR4, dirty base checkouts and slug collisions in TR2, merge drift in TR1).
- **Host instruction-file pollution:** Living in `CLAUDE.md` / `GEMINI.md` pays an always-on token tax on non-Shinobu chats, leaks into subagents (requiring `omitClaudeMd` / ignore-this-file workarounds), and competes with a target repo's own `CLAUDE.md` / `AGENTS.md`.
- **Heavy `ship` assumptions:** `sheep-ship` exists largely to undo what `create-worktree.py` created (multi-checkout merge, worktree deletion, registry unregister) and assumes direct push to `<base>`, which breaks on PR-gated / branch-protected repos.
- **Worktree fatigue on everyday work:** For small fixes, sequential tasks, or human-in-the-loop pairing, worktree ceremony outweighs the task itself.

### External Grounding

- **`obra/superpowers` (Issues #348 & #583):** A widely used Claude Code TDD/skills framework that originally mandated `using-git-worktrees` faced user pushback over setup overhead and LLM path confusion (agents editing the main checkout instead of the worktree), leading v5.0+ to make worktrees optional.
- **Two-layer consensus:** Modern agent harnesses (Claude Code `-w` / `--worktree`, Antigravity workspaces, Cursor parallel sessions, GitButler virtual branches, Jujutsu `jj`, container sandboxes) treat **methodology** and **workspace isolation** as independent layers — isolation belongs to the caller/host, not hardcoded inside the TDD loop.

---

## The 3.0 Split: Three Lean Projects

Each project owns one concern and ends up **leaner than its coupled 2.x form**:

### 1. Shinobu 3.0 — Pure, Workspace-Agnostic TDD Workflow

Shinobu's sole job is the TDD quality loop.

- **Delivery:** Installed once as a global user-level skill/plugin (e.g., `/shinobu`) rather than taking over a repo's `CLAUDE.md` / `GEMINI.md`. Zero cost on normal chats; zero subagent leakage; works immediately inside *any* git repo.
- **Workspace-agnostic:** Operates in `<cwd>` against a recorded `base_ref` (current `HEAD` or base branch). Does not know or care whether `<cwd>` is a main checkout, a feature branch, a worktree, or a container.
- **Minimal per-project config:** Auto-detects test/check commands or reads a tiny optional config (just the test/check commands — no `projects/`, `copy`, `post_create`, or `global-status.json`).
- **Natural exit at `review: pass`:** At acceptance, clean, tested, refactored, reviewed changes sit in `<cwd>` ready for the user's normal git/PR workflow. `ship` is either dropped or reduced to an optional lightweight commit/PR step.
- **No eval machinery inside Shinobu:** `shinobu_test_runs/`, `code-quality-judge.md`, `llm-judge.md`, and `measure.py` move out to Samsara so the Shinobu repo contains only the TDD skill/agent itself.

### 2. Lagann — Lean Skills & Worktree Hub

Design spec: [`LAGANN.md`](LAGANN.md).

The hub value is *preserved*, not discarded — it simply becomes its own dedicated, intentionally lean project (**Lagann**):

- **Shared cross-project skills repository:** One version-controlled home for personal skills and agents synced across hosts (Cursor, Claude Code, Antigravity), without polluting client or team repos.
- **Optional worktree lifecycle:** Owns `projects/`, `lagann.py` (`install-project`, `create`, `ship`, `destroy`, `sync`), and `lagann.code-workspace` when you *want* parallel isolation.
- **Consumes Shinobu 3.0** as one of its installed skills, and manages `shinobu`, `samsara`, and target repos as installed projects.
- **No eval harness inside Lagann:** Keeps Lagann lean and prevents `lagann.code-workspace` from exposing hidden eval rubrics to running agents.

### 3. Samsara — Standalone Evaluation & Benchmark Harness

Vision: [`SAMSARA.md`](SAMSARA.md).

Extracted from `shinobu_test_runs/` and the eval-only parts of `workflow-runtime/`:

- **Owns all evaluation assets:** `harness.py`, test cases (`cases/`, `test-case-*/`), probes, deliberate breaks, run reports, `golden.json`, and judge assets (`code-quality-judge.md`, `llm-judge.md`, `measure.py`).
- **Owns the run copies (air-gapped):** Spins up and tears down throwaway clones for every arm (Direct and Shinobu 3.0 alike) outside Lagann, so running arms never share a workspace with `evaluator.md`, probes, or rubrics.
- **Simpler than 2.x:** Because Shinobu 3.0 is workspace-agnostic, Samsara no longer needs `shinobu-workspace.yaml` registry patching, `projects/` cloning, or `worktrees/` lookup — Shinobu arms run in plain throwaway clones just like Direct.
- **Explicit version pinning:** Records the exact target commit/version (e.g., `shinobu_commit`) in `run.json` on every run for clean reproducibility across independent repos.
- **Shinobu-first, decoupled by design:** Starts focused on Shinobu 3.0 (no premature multi-tool abstraction), but its clean repo boundary lets it grow — or get leaner — over time. Installed in Lagann as a normal project for maintenance.

---

## How Parallel Tasks Work Without Worktrees Inside Shinobu

Worktrees are not gone — they move from **inside Shinobu** to **outside Shinobu (the caller/host layer)**:

- **Via Lagann:** Spin up a worktree using Lagann's worktree tooling and run Shinobu inside it.
- **Via host-native isolation:** Claude Code `claude -w`, Antigravity subagent/swarm workspaces (`share` / `branch`), Cursor parallel sessions, or containers.
- **Via plain git / wrappers:** `git worktree add` (or `worktrunk` / `autowt`) + invoke Shinobu in that directory.

You pay the worktree tax only on the parallel tasks that need it, instead of 100% of tasks.

---

## Operations Overhead Removed from Shinobu

Moving the hub/worktree layer out removes ~60–70% of Shinobu's operational machinery:

- `projects/<name>` hub cloning and `black-sheep-install-project`
- `shinobu-workspace.yaml` (`copy`, `post_create`, `url`, `gitignore`)
- `create-worktree.py`, `global-status.json`, `register-global-status.py`
- `black-sheep-cancel-worktree`
- Multi-checkout `sheep-ship` merge/integrate/close dance
- Always-on `CLAUDE.md` / `GEMINI.md` / `.cursor/rules/` rendering

*(Note: `black-sheep-test-setup` remains genuinely useful as an optional TDD setup skill.)*

### Concrete Edge Cases to Handle In-Place

1. **Dirty working tree at start:** If unrelated uncommitted edits exist in `<cwd>`, `git diff` mixes them into `green`/`refactor`/`review`. Fix: check `git status` at start — prompt to commit/stash, or start cleanly from a branch/base commit.
2. **Lossless rollback:** Without a disposable worktree folder, starting from a clean `HEAD` (or a feature branch) keeps abort/rollback trivial via git.

---

## Expected Impact & Sequencing with H1–H4

| Axis | Expected Impact of 3.0 Split |
|---|---|
| **TDD Quality** | **~Neutral** *(slightly positive by removing worktree env/path bugs)* |
| **Token Cost** | **Low–Moderate reduction (~10–20%)** *(drops `ship` spawn, worktree turns, always-on instruction tax)* |
| **Wall-Clock Time** | **Moderate reduction** *(eliminates pull/copy/install/merge/close overhead; biggest win on small tasks)* |
| **Maintenance & Bug Surface** | **Massive reduction (~60–70% less infra code)** |
| **DX, Portability & Adoption** | **Transformative** *(works in any repo in seconds, supports PR-based repos and small tasks)* |

### Why Wait Until After H2 / H3

- **Priority:** H2 and H3 target core TDD quality and token efficiency (beating Direct). The 3.0 split is a leverage/architecture transformation, not a quality bet — so H1–H4 stay first priority unless hub/worktree friction actively blocks dogfooding or experiments.
- **Major synergy with H2 + H3:** Today, even without worktrees, Shinobu 2.3 still has to hide `current-task/spec.md` and `log.md` from git and archive them into `docs/archive/<slug>/`. If **H3 (`plan` + `red` merged)** and **H2 (executable tests as source of truth)** hold, `spec.md` and `docs/archive/` disappear — the failing test file *is* the contract, and every artifact the pipeline produces is normal repo code. At that point, extracting Shinobu 3.0 becomes almost purely **deleting infrastructure** rather than designing a new state-storage layer.
