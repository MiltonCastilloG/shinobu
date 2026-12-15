# Analysis & Improvement Plan: Test Run 1 (`patient-list-sort`)

Date: 2026-12-08  
Source report: [`docs/TEST_RUNS/TEST_RUN_1.md`](./CASE_1_TEST_1.md)

---

## 1. Executive Summary

In Test Run 1, Shinobu and a direct Claude Code session built the exact same feature (`jung` 2.13 `patient-list-sort`) on the same repository using the same model (`claude-sonnet-5-5`). Shinobu underperformed on every dimension:

| Metric | Direct session (A) | Shinobu pipeline (B) | Delta |
|---|---:|---:|---|
| Outcome | Merged & pushed to `main` | Stuck on sync / merge conflicts | Failed |
| Active time | 3.7 min | ≈36.0 min | **9.7× slower** |
| Estimated cost | \$0.64 | \$10.27 | **16× more expensive** |
| Cold starts / API calls | 1 / 32 | 62 / 390 | **62× starts** |
| User interruptions | 0 questions | 8 questions in 6 prompts (10 total stops) | High friction |
| Code quality | Cohesive API + UI design, clean lint | Broken API contract, compensating patch, half-built ARIA radio + `biome-ignore` | Worse |

**Core diagnosis:** This was not a model failure—both runs used the same model. It was a **structural failure**. Shinobu's current pipeline enforces micro-TDD isolation with cold-start subagents that are blind to the overall design, lacks fast lint/typecheck gates, pays heavy LLM orchestration overhead for mechanical bookkeeping, and stops too aggressively on flakes and obvious defaults.

---

## 2. Systemic Failure Modes (Mapped to Shinobu's Architecture)

### 2.1 Architectural Blindness ("Micro-TDD with Blindfolds")
- **Where it happens:** `workflow-runtime/skills/spec-maker/SKILL.md`, `workflow-runtime/skills/green-implementation/SKILL.md`, `workflow-runtime/skills/green-refactor/SKILL.md`, `workflow-runtime/skills/shinobu/scripts/loop.py`.
- **Why it broke:**
  - `spec-maker` explicitly forbids *how* (no file paths, no architecture, no design).
  - `green-implementation` mandates *"make the smallest implementation change that makes it pass"* and only receives the git diff—never the spec, the remaining scenarios, or a design plan.
  - Because Scenario #1 only needed a default sort order, Green #1 sorted `GET /api/patients` on the server. That silently broke other callers (`Inbox.tsx`), forcing Scenario #8 to add a compensating re-sort patch.
  - `green-refactor` is forbidden from changing behavior or touching tests, permanently locking in shortsighted architectural decisions made during Scenario #1.

### 2.2 Cold-Start & Bookkeeping Tax (16× Cost, 10× Time)
- **Where it happens:** `workflow-runtime/skills/shinobu/scripts/loop.py`, `.agents/agents/shinobu.md`, `workflow-runtime/skills/current-task-update/SKILL.md`.
- **Why it broke:**
  - **62 cold starts** wrote 2.16M cache tokens (20× the direct session). `loop.py run` spawns a fresh headless CLI process (`claude -p`) for every single `red` and `green` step (9 scenarios = 18 cold processes).
  - **`sheep-status` is an LLM subagent** used only to invoke `update-status.py`. Its 16 spawns cost **\$1.28 (12% of total cost)** and 2.2 min—nearly equal to all 9 green implementations combined (\$1.29)—even though `loop.py` already calls `update-status.py` directly in Python (`_write_status`) at \$0 cost.
  - Re-spawning `shinobu` 10 times (\$1.85) plus parent relaying (\$1.40) added \$3.25 in pure orchestration overhead.

### 2.3 Missing Fast Feedback Gates (Lint, Typecheck, Visual Assertions)
- **Where it happens:** `shinobu-workspace.yaml`, `workflow-runtime/skills/red-implementation/SKILL.md`, `workflow-runtime/skills/review-execution/SKILL.md`.
- **Why it broke:**
  - Project registry `test:` blocks only define `run_one` and `run_all`—there is no `lint` or `typecheck` command.
  - Biome only ran at the pre-commit hook during `sync` (the very last step), after code was already reviewed and accepted. The cheapest escape hatch at that point was `// biome-ignore lint/a11y/useSemanticElements` instead of implementing native `<input type="radio">` or a proper accessible control.
  - `red-implementation` translated "visibly selected" into `aria-checked`, allowing an invisible control to pass until human/review inspection caught it.

### 2.4 Brittle Full-Suite Gating & Uncovered Stop Rules
- **Where it happens:** `workflow-runtime/skills/green-refactor/SKILL.md`, `workflow-runtime/skills/red-refactor/SKILL.md`, `workflow-runtime/skills/spec-maker/SKILL.md`.
- **Why it broke:**
  - Both refactor skills require running `run_all` (the entire repository test suite) before and after editing with **"Do not retry. A failure — flaky, pre-existing, or otherwise — is a question."** Under parallel machine load (task 2.12 running simultaneously), unrelated `app-load` timeouts caused 2 stops and a 17-minute side session.
  - `spec-maker` defaults to *"when in doubt, return the question in `open_questions` and stop — do not guess"*, producing 3 product questions whose answers matched obvious defaults that the direct session chose automatically.

### 2.5 No Task-Freshness or Mid-Flight Migration Hygiene
- **Where it happens:** `workflow-runtime/skills/start-task/SKILL.md`, `workflow-runtime/skills/shinobu/scripts/loop.py`, `workflow-runtime/skills/sync-task/SKILL.md`.
- **Why it broke:**
  - Nothing re-fetched `main` or checked whether the task was already marked Done after `start`. The pipeline burned \$10 building work that had already landed on `main` 3.5 hours earlier.
  - The `scenarios.v2 → v3` format change in `loop.py` hard-rejected an in-flight task instead of migrating it, costing 2 extra user turns and \$0.78.

---

## 3. Prioritized Improvement Plan

### Tier 1 — High-ROI, Low-Risk Fixes (Eliminate Waste & Avoidable Stops)

These directly cut ~40–50% of overhead and remove most avoidable interruptions without redesigning the whole pipeline.

1. **Eliminate `sheep-status` as an LLM subagent**
   - **Change:** Allow `shinobu` to invoke `update-status.py` directly via shell (matching how `loop.py` already calls `_write_status()`), and deprecate `sheep-status`.
   - **Impact:** Saves ~12% cost (\$1.28/run) and ~2+ min per task immediately.
   - **Files:** `.agents/agents/shinobu.md`, `workflow-runtime/skills/shinobu/routing.json`.

2. **Add `check` (lint + typecheck) to the project registry and pipeline**
   - **Change:** Support an optional `check` (or `lint` / `typecheck`) command in `shinobu-workspace.yaml` under `test:`. Run it inside `green-refactor` and `review-execution`.
   - **Change:** In `review-execution`, flag new lint/type suppressions (`biome-ignore`, `eslint-disable`, `@ts-ignore`) as blocking unless justified.
   - **Impact:** Catches lint, a11y, and type issues before `review` and `sync`, eliminating late suppression hacks.
   - **Files:** `shinobu-workspace.yaml`, `workflow-runtime/skills/shinobu/scripts/loop.py`, `workflow-runtime/skills/green-refactor/SKILL.md`, `workflow-runtime/skills/review-execution/SKILL.md`.

3. **Scope refactor test gates and allow 1 flake retry**
   - **Change:** Run the task's test file (plus affected package tests if configured) in `green-refactor` and `red-refactor`; reserve `run_all` for `review-execution`.
   - **Change:** Allow **1 automatic retry** on test timeout/flake before escalating to `open_questions`.
   - **Impact:** Prevents unrelated full-suite flakes under load from halting the pipeline.
   - **Files:** `workflow-runtime/skills/green-refactor/SKILL.md`, `workflow-runtime/skills/red-refactor/SKILL.md`, `workflow-runtime/skills/shinobu/scripts/loop.py`.

4. **Flip `spec-maker` to default-first**
   - **Change:** Apply sensible, reversible defaults (recorded in `assumptions`) when the task is silent; stop with `open_questions` only for genuinely irreversible or ambiguous product forks.
   - **Impact:** Eliminates unnecessary back-and-forth before work begins.
   - **Files:** `workflow-runtime/skills/spec-maker/SKILL.md`.

5. **Add a stale-task check before `loop.py run` and `sync`**
   - **Change:** Fetch `origin/<base_branch>` and check whether the task source file or recent commits on `main` already closed/implemented the task before starting the build loop or attempting `sync`.
   - **Impact:** Prevents duplicating already-shipped work and late merge conflicts.
   - **Files:** `workflow-runtime/skills/shinobu/scripts/loop.py`, `workflow-runtime/skills/sync-task/SKILL.md`.

---

### Tier 2 — Core Quality & Token-Cost Fixes

These address *why* Shinobu produced worse code and spent 16× the tokens.

6. **Add a lightweight Design step before the first `red`**
   - **Change:** Before `red` runs, inspect the codebase and write a short `design.md` (15–30 lines) covering:
     - API contract (fields added vs preserving existing behavior/order for other callers)
     - Responsibility split (backend vs UI)
     - UI component & accessibility pattern
     - Schema/index or performance considerations
   - **Change:** Pass `design.md` and the full `scenarios.json` list into `red`, `green`, and `green-refactor` so Green #1 builds *toward* the intended architecture rather than making shortsighted local patches.
   - **Impact:** Directly fixes the "blind men and the elephant" architectural failure.

7. **Eliminate per-scenario cold starts in `loop.py`**
   - **Option A — Session reuse:** Reuse a persistent CLI session across scenarios in `loop.py run` (e.g., via `--resume <session_id>`, or one persistent session for `red` and one for `green`). Cuts 20× cache-write overhead and gives Green continuity across scenarios.
   - **Option B — Coarser scenarios / batched TDD:** Strictly enforce `scenario-maker`'s 2–5 scenario cap for small tasks, or allow writing all `red` cases in one pass and implementing them cohesively in one `green` pass (still verified against each case).
   - **Impact:** Largest lever for bringing cost and active time close to a direct session.

8. **Tighten `red-implementation` for user-visible behavior**
   - **Change:** Instruct `red` that when a scenario specifies visual state (*"visibly selected"*, *"highlighted"*, *"shown"*), checking ARIA attributes alone (`aria-checked`) is insufficient—assert visible class/style/text or both.
   - **Impact:** Prevents tests from passing on broken/invisible UI and reduces review rework loops.

---

### Tier 3 — Strategic Pipeline Evolution

9. **Support schema migration for in-flight tasks**
   - **Change:** When introducing breaking artifact formats (like `scenarios.v2 → v3`), provide an automatic upgrader or fallback reader in `loop.py` instead of rejecting active worktrees.

10. **Introduce a "Light Track" for small tasks**
    - Even with Tiers 1–2 implemented, a 14-step pipeline (worktree → spec → scenarios → red/green loop → 2 refactors → review → acceptance → sync → archive → sync → integrate → close) is heavy for a 50-line UI feature.
    - **Proposal:** Offer two tracks:
      - **Light track** (`start → design → implement+test → review → sync`) for small, well-scoped tasks (< ~150 LOC).
      - **Full TDD loop** for complex, multi-file, or high-risk features where strict scenario-by-scenario isolation pays off.

---

## 4. Recommended Next Steps (Execution Order)

1. **Phase 1 (Quick wins — 1 PR):**
   - Replace `sheep-status` LLM calls with direct `update-status.py` calls from `shinobu`.
   - Add `check` (lint + typecheck) to `shinobu-workspace.yaml` and wire it into `green-refactor` and `review-execution`.
   - Scope `green-refactor` / `red-refactor` to task tests + 1 flake retry; keep `run_all` in `review-execution`.
   - Update `spec-maker` to default-first and `red-implementation` to require visual assertions for visual clauses.
2. **Phase 2 (Architecture & cost — 1–2 PRs):**
   - Add the lightweight `design` step and pass design + full scenario list to `red` and `green`.
   - Add session reuse (or batched red/green) in `loop.py` to eliminate per-scenario cold starts.
   - Add stale-task check against `origin/<base_branch>` before `loop.py run` and `sync`.
3. **Phase 3 (Validation — Test Run 2):**
   - Re-run the exact same A/B comparison (Shinobu vs direct session, same model, same task) on the next small feature before adding more pipeline features.
   - **Target benchmarks for Test Run 2:**
     - Cost: **≤ 3×** direct session (down from 16×)
     - Active time: **≤ 2.5×** direct session (down from 9.7×)
     - Avoidable user stops: **0–1** (down from 9)
     - Code quality: **Equal or better** than direct session (clean lint, intact API contract, accessible UI).
