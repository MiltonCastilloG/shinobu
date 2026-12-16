# Samsara — Evaluation & Benchmark Harness Vision

Date: 2026-12-16  
Status: **Vision / concept** (pre-build — not yet a build plan).  
Related: [`SHINOBU_3.0_VISION.md`](SHINOBU_3.0_VISION.md) · [`LAGANN.md`](LAGANN.md)

---

## Purpose

**Samsara** is the third project born out of the Shinobu 3.0 split. It extracts everything related to measuring, probing, breaking, and judging agent runs out of Shinobu — leaving **Shinobu 3.0** as a pure TDD skill/agent and **Lagann** as a lean workspace/skills hub.

Initially, Samsara will only test **Shinobu 3.0** (no premature multi-tool compatibility layer), but living in its own repository keeps it decoupled so it can evolve — or become leaner — without bloating either Shinobu or Lagann.

---

## Why Separate from Both Shinobu and Lagann

1. **Keeps Lagann genuinely lean:** Lagann's job is daily-driver worktrees and cross-host skill sync. Keeping multi-case eval definitions, probes, deliberate breaks, run reports, and LLM-judge rubrics out of Lagann prevents scope creep.
2. **Air-gap against eval leakage:** Running arms must never see `evaluator.md`, probes, or judge rubrics. Because Samsara owns and runs its own throwaway clones outside `lagann.code-workspace`, running agents cannot grep or index evaluation materials.
3. **Cleaner Shinobu 3.0:** Shinobu's repository stops carrying test-run history, judge agents, and measurement scripts — only the TDD workflow itself ships.
4. **Simpler harness after 3.0:** Because Shinobu 3.0 is workspace-agnostic, Samsara no longer has to patch `shinobu-workspace.yaml`, clone into `projects/`, or track `worktrees/`. Shinobu arms and Direct arms both run in plain throwaway clones.

---

## What Samsara Owns

- **Harness CLI (`harness.py`):** `new`, `prompts`, `wait`, `backup`, `check`, `breaks`, `measure`, `judge-prep`, `judge-verify`, `teardown`.
- **Test cases & history:** `cases/` (`case.json`, specs, probes, deliberate breaks) and `test-case-*/` (definitions, briefs, `evaluator.md`, overviews, run reports).
- **Judge & measurement assets:** `code-quality-judge.md`, `llm-judge.md`, `measure.py`, `golden.json` (moved out of `workflow-runtime/` so they never ship as user-facing Shinobu skills).
- **Run copies & raw data (external, gitignored):** Owns the lifecycle of private bare origins and throwaway per-arm run clones (e.g., under `~/repositories/samsara-runs/` or `~/repositories/shinobu-test-runs/`), completely outside Lagann.

---

## Key Upgrades Over the 2.x Harness

1. **Unified arm execution:** Both `direct` and `shinobu` arms run in plain throwaway clones with `<cwd>` set to the clone. All 2.x hub plumbing (`shinobu-workspace.yaml` injection/backup, `projects/`, `worktrees/`) is deleted.
2. **Explicit commit/version pinning in `run.json`:** Every run records the exact commit hash (and/or skill version) of the system under test (e.g., `shinobu_commit`) plus the Samsara harness commit, giving clean traceability across independent repositories.
3. **Maintained inside Lagann, executed outside Lagann:**
   - **Repo location:** Installed as a normal project at `lagann/projects/samsara` via `lagann.py install-project` (alongside `lagann/projects/shinobu` and target repos) so you can develop and ship changes to Samsara with Lagann's worktree workflow.
   - **Run data location:** Private bare origins, throwaway per-arm clones, and raw transcripts stay **outside** Lagann (e.g., `~/repositories/samsara-runs/`), keeping `lagann/` lean and ensuring running arms never share a workspace with `lagann/projects/samsara` (`evaluator.md`, probes, rubrics).

---

## Intentional Non-Goals (v1)

- **No premature multi-tool abstraction:** Shinobu 3.0 (+ Direct baseline) is the only target at first; generalize the adapter only if/when a second workflow is actually tested.
- **No coupling to Lagann internals:** Samsara does not depend on `lagann.py` or `lagann-workspace.yaml` to run evaluations.
