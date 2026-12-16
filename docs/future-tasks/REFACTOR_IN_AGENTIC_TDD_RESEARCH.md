# Research Report: The `refactor` Step in Agentic TDD (Shinobu)

Date: 2026-12-12  
Status: **Research & Design Proposal** (read-only analysis; no `workflow-runtime/` changes made)  
Context: [`NEXT_STEPS.md`](../../shinobu_test_runs/test-case-1/NEXT_STEPS.md) (§5) · [`SHINOBU_HYPOTHESIS.md`](SHINOBU_HYPOTHESIS.md)  

---

## Executive Summary

Across Shinobu 2.0 Test Runs 3–8, Variant B's unconditional `sheep-refactor` pass ran **7 times** (\$0.17–\$0.23 per pass; \$0.35 across two passes in TR5 B; 0.9–1.8 min each) and changed **0–2 lines** in nearly every run—yet blind `code-quality-judge` evaluations still found clear, refactorable smells in TR5 B, TR6 B, TR7 B, and TR8 B. Meanwhile, Variant A (`build-task`) silently skipped its refactor step in TR5 and TR7 and still scored **4.3** and **4.5** on the judge.

Both internal diagnostics and external empirical evidence point to the same conclusion: **an undirected, open-ended LLM refactor pass is structurally biased toward timid no-ops on real smells and risky ripples on cross-module edits.** The fix is not to merge `refactor` into `review` (already dropped to preserve review independence) nor to delete it blindly, but to:
1. **Upgrade `refactor` to v2:** replace vague cleanup prose with a **sensor-fed, checklist-driven** refactor pass that audits explicit smell classes (cross-file duplication, boundary leaks, dead exports, overloaded state/unsafe casts, test waits/bloat) under strict contract-freeze guardrails.
2. **Prove quality ROI first, then gate conditionally:** validate `refactor` v2 on existing TR7 B and TR8 B checkpoints before adding a **two-tier deterministic trigger** (`jscpd` + `knip` + `biome` complexity/casts + lightweight diff-hygiene rules) calibrated for **high recall** via historical replay and synthetic smell injection.

---

## 1. Diagnosis: Why Shinobu's Current `refactor` Skills Missed TR5–TR8 Smells

### Observed Baseline (TR3–TR8)

| Run | Refactor Cost · Time | What `sheep-refactor` Changed | Smells Still Flagged by Blind `code-quality-judge` |
|---|---:|---|---|
| **TR3 B** | \$0.17 · 0.9 min | **0 lines** (no change made) | — |
| **TR4 B** | \$0.22 · 1.2 min | Minimal tweak | — |
| **TR5 B** | \$0.35 · 3.4 min *(2 passes)* | 1 simplified lookup + 1 "already queued" set | Duplicated 3s polling `useEffect` across `PatientDetail.tsx` & `SessionDetail.tsx`; raw SQL in `analysis-queue.ts`; upload `error` state reused for retry; 4× `sleep(3600)` in tests |
| **TR6 B** | \$0.17 · ~1.0 min | Moved 1 code line, tidied 2 test lines | Unused `analysisQueueIdle` export; shared `error` state; `as any`/`as never` casts; `setTimeout` waits in tests |
| **TR7 B** | \$0.23 · 1.5 min | Merged 2 migration loops; left tests untouched | 3rd copy of `optionalText`; `getTherapist`/`saveTherapist` placed after `export const db = openDb()`; 986-line monolithic test file |
| **TR8 B** | \$0.19 · ~1.1 min | Replaced 1 hard-coded interval + minor test tidy | Duplicated `POLL_MS` polling & `handleRetry` across two pages; raw SQL in `analysis-queue.ts`; `sleep(50–150)` in tests |
| **TR5 A / TR7 A** | \$0 *(skipped by `build`)* | Explicitly skipped despite `build-task` step 4 | Judge scored **4.3** (TR5 A) and **4.5** (TR7 A) |

### Five Structural Root Causes in Current Skills

Inspecting [`sheep-refactor.md`](../../workflow-runtime/agents/sheep-refactor.md), [`green-refactor/SKILL.md`](../../workflow-runtime/skills/green-refactor/SKILL.md), [`red-refactor/SKILL.md`](../../workflow-runtime/skills/red-refactor/SKILL.md), [`build-rules.md`](../../workflow-runtime/skills/build-task/build-rules.md), and [`build-task/SKILL.md`](../../workflow-runtime/skills/build-task/SKILL.md) reveals five specific failure mechanisms:

1. **Underspecified, zero-shot cleanup prompt.** `green-refactor` is 14 lines with a single instruction (*"simplify, remove duplication, split it into sensible modules"*); `red-refactor` is 12 lines (*"shared helpers and fixtures, naming, file layout"*). Without concrete smell categories or diagnostic inputs, the agent defaults to micro-cosmetic edits (renaming a constant, merging two adjacent loops) and stops.
2. **Diff-only tunnel vision hides repo-level smells.** `green-refactor` defines scope strictly via `git diff $(git merge-base …)` plus untracked files. That blinds the agent to repository-context smells:
   - The 3rd copy of `optionalText` living in sibling files (TR7 B).
   - File-layout convention violations like placing `getTherapist`/`saveTherapist` after `export const db = openDb()` (TR7 B).
   - Architectural boundary leaks like raw SQL in `analysis-queue.ts` when `db.ts` owns SQL queries (TR5/TR8 B).
   - Unused exports like `analysisQueueIdle` (TR6 B) whose callers (or lack thereof) require a repo-wide reference check.
3. **Asymmetric risk incentive rewards doing nothing.** `sheep-refactor` is told `Read nothing in current-task/`, `Behaviour is frozen`, and `ask only if a cleanup would change behaviour`, while its completion gate is solely `run_all` + `check` passing + `- refactor: done`. Doing 0–2 lines passes 100% of gates with zero regression risk; extracting a shared `usePolling` hook across two React pages (TR5/TR8) or splitting a 986-line test file (TR7) carries real breakage risk with no explicit mandate to attempt it.
4. **Rigid pass separation blocks cross-boundary and test-mechanics cleanup.** Pass 1 (`green-refactor`) cannot touch tests, so it will not remove an unused export (`analysisQueueIdle`) if it suspects tests or callers might depend on it. Pass 2 (`red-refactor`) says *"If a change would alter what a test checks, stop and leave that test as it was"*—causing it to leave `sleep(3600)`/`setTimeout` waits (TR5/TR6/TR8) untouched because replacing timers feels like altering test mechanics.
5. **No accountability for Variant A skips.** `build-task/SKILL.md` step 4 delegates to `green-refactor` and `red-refactor`, but its result line (`- build: done`) does not record whether refactoring ran, allowing `build` to skip it silently in TR5 and TR7.

---

## 2. What External Evidence Says

External literature and practitioner experience cleanly separate into **empirical studies/benchmarks** and **practitioner experiments/essays**.

### Summary of Evidence

| Source | Type | Key Finding | Relevance to Shinobu |
|---|---|---|---|
| **Noei & Zou** — *"An Empirical Study on the Code Refactoring Capability of Large Language Models"* (preprint Nov 2024; later ACM TOSEM) | Empirical study (30 Java repos) | LLMs excel at localized, pattern-based smells (*magic numbers, long statements, empty catch*), matching or beating humans (+20.1% smell reduction for StarCoder2 on targeted subsets; >90% pass@5 for GPT-4o/DeepSeek-v3), but trail humans on architectural smells (*broken modularization, deficient encapsulation*). Structured prompting (CoT / one-shot) significantly beats zero-shot prompts. | Explains why zero-shot `green-refactor` only did local 1-line tweaks and missed cross-page duplication and boundary leaks. |
| **Pomian et al.** — [*EM-Assist: Safe Automated ExtractMethod Refactoring with LLMs*](https://arxiv.org/abs/2405.20551) (May 2024, ESEC/FSE) | Empirical study + IDE tool | Combining static-analysis candidate filtering/safety checks with LLM ranking & extraction reached **53.4%** top-5 recall on real-world projects vs. **39.4%** for pure static analysis, with **94.4%** positive developer rating. | Static analysis + LLM beats either alone: deterministic tools localize candidates safely; LLMs execute the semantic extraction. |
| **RefactorBench** — [*Evaluating Stateful Reasoning in Language Agents Through Code*](https://arxiv.org/abs/2503.07832) (UC Berkeley & Microsoft, March 2025, ICLR) | Empirical benchmark | Multi-file compositional refactoring remains hard for agents (**12%–35%** resolution vs. **87%** for humans) due to context flooding, dependency localization errors, and unrecovered intermediate broken states. | Justifies strict scoping, incremental edit-and-verify steps, and avoiding sprawling architectural rewrites in a single pass. |
| **SmellBench** — [*Evaluating LLM Agents on Architectural Code Smell Repair*](https://arxiv.org/abs/2605.07001) (May 2026) & [*Towards Fine-Grained Evaluation of Code Agents on Refactoring Tasks*](https://arxiv.org/abs/2606.05574) (June 2026) | Empirical benchmarks (294 injected-smell cases) | Agents that solve >70% of localized bug fixes drop sharply on architectural smells due to cross-module complexity, false-positive detectors, and **introducing new smells** during repair. Controlled smell injection into clean repos enables exact recall and regression measurement. | Directly informs both our guardrails (preventing secondary smell/bug injection) and our **synthetic smell-injection recall validation protocol**. |
| **When LLM-Generated Refactorings Ripple** — [*An Empirical Study of Repository Adoption Readiness*](https://arxiv.org/abs/2610.24790) (Oct 2026) | Empirical study | **93.8%** (1,365) of candidate LLM refactorings carried high contract/dependency risk, **19.9%** failed behavioral-equivalence indicators, and **7.3%** broke downstream callers—even when local compilation/unit tests passed. | Proves why `refactor` must **freeze public contracts/exports** and verify against the full repository test suite + typecheck after each change. |
| **Song (2026)** ([arXiv:2603.12123](https://arxiv.org/abs/2603.12123), abstract only) & **Imbue** ([Apr 2026](https://imbue.com/blog/2026-04-29-how-ai-code-review-can-make-correct-code-worse)) | Empirical abstract + vendor blog | Same-session review finds fewer bugs than fresh review (F1 21.7% vs. 28.6%), and agents fixing review findings can break working code. | Confirms Shinobu's prior decision not to merge `refactor` into `review`. |
| **Birgitta Böckeler** (Thoughtworks) — [*TDD inside the agent loop — theater or actual value?*](https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html) (Aug 2026) | Practitioner experiment | Blind Opus judging Sonnet across small/medium/large tasks found **no quality advantage** from forcing strict inner-loop TDD at **3×–8× token cost**; non-TDD runs scored slightly higher via upfront design. Recommends **outcome-based sensors** over process rituals. | Directly mirrors Shinobu's TR5/TR7 data (A/Direct matching or beating B's strict loop). Supports replacing ritualistic unconditional `refactor` with **sensor-triggered** cleanup. |
| **Birgitta Böckeler** — *"Harness Engineering for Coding Agent Users"* (martinfowler.com, Apr 2026) | Practitioner framework | Splits agent feedback into **computational sensors** (deterministic, cheap: linters, types, static analysis) and **inferential sensors** (expensive, non-deterministic: LLM review/refactor). | Blueprint for Shinobu's deterministic pre-flight trigger feeding exact diagnostics into `sheep-refactor`. |
| **Ryan Lopopolo** (OpenAI) — [*Harness engineering: leveraging Codex in an agent-first world*](https://openai.com/index/harness-engineering/) (Feb 2026) | Practitioner case study | Autonomous agents amplify repo entropy; manual cleanup Fridays (20% eng time) didn't scale. Replaced with **golden invariants + periodic background "garbage collection" agents** opening small targeted refactor PRs. | Shows that high-throughput agent teams keep refactoring **targeted to invariant violations** rather than unbounded per-task sweeps. |
| **Kent Beck** — [*Augmented Coding: Beyond the Vibes*](https://tidyfirst.substack.com/p/augmented-coding-beyond-the-vibes) (June 2025) & **Simon Willison** — [*Agentic Engineering Patterns: Red/green TDD*](https://simonwillison.net/guides/agentic-engineering-patterns/) (Feb 2026) | Practitioner essays | Separate structural changes (*Tidy First*) from behavioral changes; green tests provide the safety net that lets agents refactor safely without drifting off-spec. | Validates keeping structural cleanup strictly behavior-preserving behind a green test suite. |
| **Anthropic** — [`code-simplifier` plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-simplifier) | Production agent pattern | Dedicated post-green subagent using a **verify-then-simplify** protocol with explicit anti-bloat rules (flatten nested conditionals, remove redundant wrappers, enforce `CLAUDE.md` conventions). | Confirms a dedicated post-green subagent *can* work when given explicit, concrete simplification rules rather than vague prose. |

### Architectural Takeaway: Dedicated vs. Integrated vs. Post-Review

- **Fold into `green`?** Works in Variant A (single context), but in Variant B `green` is deliberately constrained to *"simplest code that passes tests"* and already spends \$0.42–\$0.89. Adding refactoring to `green` risks context dilution and silent skipping (as seen in TR5 A / TR7 A).
- **Merge with `review`?** Already dropped—degrades review independence (Song 2026).
- **Recommended architecture:** Keep `sheep-refactor` as a **dedicated post-green, pre-review pass**, but transform it from an *unconditional open-ended sweep* into a **sensor-fed, checklist-driven surgical pass** triggered conditionally once its quality ROI is proven.

---

## 3. Recommended Design for `refactor` Skill v2

### Core Shift: From Open-Ended Tidying to Sensor-Fed Checklist Audit

1. **Accept deterministic sensor findings in the prompt** (when available): exact file paths, line numbers, clone pairs (`jscpd`), unused exports (`knip`), and lint/complexity/pattern hits.
2. **Require an explicit Audit Summary in the reply** (`Checked / Fixed / Skipped-with-reason` per checklist category) so the agent cannot silently gloss over smells.
3. **Allow a fast no-op exit** if every checklist item is genuinely clean (no redundant edits).

### Pass 1: `green-refactor` v2 Checklist (Implementation)

Inspect the task diff **plus** surrounding sibling files / shared utilities where new helpers or queries were added:

| # | Smell Category | Concrete Check (Mapped to TR5–TR8 Misses) | Allowed Action |
|---|---|---|---|
| 1 | **Duplication (in-diff & sibling)** | Repeated hooks, polling loops, retry handlers across 2+ modified files (TR5/TR8 `useEffect`/`handleRetry`), or a new helper duplicating an existing repo helper (TR7 `optionalText` — grep repo for helper name/signature first). | Reuse existing repo helper, or extract a local shared helper/hook if duplicated ≥ 2× across ≥ 8 lines. |
| 2 | **Boundary & layout fit** | Data access / raw SQL placed in service/queue modules when a dedicated DB layer (`db.ts`) owns queries (TR5/TR8); functions appended after module-level singleton initialization like `export const db = openDb()` (TR7). | Move queries behind the existing DB module; place declarations in the file's established section order. |
| 3 | **Dead code & unused exports** | Any new export or helper in the diff with 0 external callers outside its own file (TR6 `analysisQueueIdle`, or `knip` output). | Unexport or delete dead code. *(Only if tests don't import it; if tests import a dead prod export, log as skipped for review/red.)* |
| 4 | **State & type hygiene** | Overloaded UI state reusing one error/loading variable for unrelated actions (TR5/TR6 upload vs. retry `error`); new `as any` / `as never` casts in the diff (TR6). | Separate orthogonal state slots; replace unsafe casts with proper narrowing/types. |
| 5 | **Complexity & nesting** | Functions in the diff with deep nesting (>3 levels) or excessive cognitive complexity (flagged by `biome`/linter). | Flatten with early returns or extract cohesive internal helpers. |

### Pass 2: `red-refactor` v2 Checklist (Tests)

*(Complements Addition A in `red-implementation`, acting as a safety net for test smells that slip through.)*

| # | Smell Category | Concrete Check | Allowed Action |
|---|---|---|---|
| 1 | **Real-time waits** | `sleep(…)` / `setTimeout(…)` waits in test diff (TR5/TR6/TR8). | Replace with deterministic `waitFor` / event / fake-timer helpers *only if* assertions remain identical and tests stay green. |
| 2 | **Monolithic test file / setup duplication** | New test file > 350 LOC (TR7 986-line file) or repeated setup blocks across ≥ 3 `describe`/`it` blocks. | Extract shared local fixture/factory helpers; split by logical scenario group while preserving exact `S1:`..`Sn:` test names and assertions. |
| 3 | **Dead mocks & unused helpers** | Unused mock setup or helper functions left behind after `red` handbacks. | Remove dead test scaffolding. |

### Guardrails Against Destructive / Ripple Regressions

Grounded in *When LLM-Generated Refactorings Ripple* (arXiv:2610.24790) and *RefactorBench* (arXiv:2503.07832):
- **Public-contract freeze:** Never rename or change signatures of exported APIs, HTTP routes, DB schemas, or UI selectors asserted by tests. Refactor *internals* and *internal* shared helpers only.
- **One smell per edit-and-verify cycle:** Apply one logical refactoring at a time, then run `run_file` (or `run_all`) + `typecheck`. If an extraction fails tests twice, **revert it immediately** and record it under `Skipped (broke tests)` rather than spiraling into behavioral changes.
- **No-spec discipline preserved:** Keep `Read nothing in current-task/` so `refactor` treats the green test suite as the behavioral boundary.
- **Variant A accountability:** Update `build-task/SKILL.md` result format to `- build: done | refactor: <summary or skipped-clean>` so `build` cannot silently ignore step 4.

---

## 4. Conditional Trigger Design & Recall Validation Protocol

**Principle (from `NEXT_STEPS.md` §5):** Do *not* gate `refactor` until `refactor` v2 proves it raises blind judge quality on smelly tasks. Once proven, use a **two-tier deterministic pre-flight gate** (0 LLM tokens, ~1–3s wall time) to decide whether to spawn `sheep-refactor`—and pass its exact output into `sheep-refactor`'s prompt when it fires.

### Candidate Deterministic Triggers (TypeScript/JS Stack like `jung`)

| Tier | Signal / Tool | Concrete Threshold | TR5–TR8 Smells Caught |
|---|---|---|---|
| **1. Duplication** | `jscpd` (diff-touched files + sibling directory) | Any clone ≥ 5 lines / ≥ 35 tokens involving ≥ 1 diff line | TR5/TR8 duplicated polling `useEffect` & `handleRetry`; TR7 3rd `optionalText` |
| **1. Dead exports** | `knip --reporter json` (filtered to diff files) | ≥ 1 unused export, file, or symbol in diff | TR6 unused `analysisQueueIdle` |
| **1. Complexity & casts** | `biome` / `eslint` (`noExcessiveCognitiveComplexity`, `noExplicitAny`) + regex for `as never` in diff | Any new complexity warning or unsafe cast in added lines | TR6 `as any` / `as never`; deeply nested logic |
| **1. Repo-hygiene regex** | Lightweight diff-scanner script (<50 LOC) | (a) `sleep(` / `setTimeout(` in test diff; (b) `db.prepare` / raw SQL outside `db.ts`; (c) new test file > 350 LOC | TR5/TR6/TR8 test sleeps; TR5/TR8 raw SQL leak; TR7 986-line test file |
| **2. Scale safety net** | `git diff --numstat` (feature files only) | Net added feature LOC ≥ 250 **or** ≥ 5 feature files changed | Catches architectural/layout smells (`getTherapist` placement in TR7, shared `error` state in TR5/TR6) even when micro-detectors stay quiet |

**Routing rule:**
- **0 triggers fired:** Skip `sheep-refactor` (log `- refactor: skipped | clean deterministic gate`), saving ~\$0.19–\$0.23 and ~1.2 min.
- **≥ 1 trigger fired:** Spawn `sheep-refactor` v2 with the exact JSON/text list of triggered findings prepended to its prompt.

### Recall Validation Protocol (Proving It Fires When Needed)

A conditional trigger that only saves money by silently skipping real debt is a net regression. Validate **recall before enabling gating** in three stages:

1. **Stage A — Offline Historical Replay (0 LLM cost):**
   - Run the deterministic trigger script against the pre-refactor diffs of **TR3–TR8** (both Variant A and B).
   - **Pass bar:** **100% recall** (fires on TR5 B, TR6 B, TR7 B, TR8 B) and surfaces at least one real judge-flagged smell per run. Record trigger rate on cleaner runs (TR7 Direct / TR7 A) to estimate token savings.
2. **Stage B — Synthetic Smell-Injection Suite (SmellBench-style, 0 LLM cost):**
   - Start from a clean baseline diff (e.g., TR7 Reference `20d37a6` or TR7 A) and create **7 single-smell mutations**: (1) duplicated 10-line React hook, (2) unused exported helper, (3) `as any` cast, (4) raw SQL in non-DB module, (5) `sleep(200)` in test, (6) 400-line monolithic test file, (7) cognitive-complexity >15 function.
   - **Pass bar:** **≥ 90% recall** (≥ 6/7 mutations trigger) and **≤ 20% false-positive rate** on clean diffs.
3. **Stage C — Shadow-Mode Calibration (3–5 live runs):**
   - Log `trigger_decision: fire | skip` + sensor findings before running `sheep-refactor` v2 unconditionally.
   - Cross-check against blind `code-quality-judge` output: if the judge flags a refactorable smell on any run where `trigger_decision == skip`, treat it as a **false negative** and add/tune a detector before turning gating on.

---

## 5. Minimum Experiment Plan

Aligned with `NEXT_STEPS.md` §5 (*one variable at a time; prove quality ROI first, then gate*):

### Phase 1: Prove `refactor` v2 Quality Delta (Replay Experiment)
- **Setup:** Take the saved pre-refactor worktree checkpoints from **TR7 B** (`jung` 5.2, baseline judge **3.0**) and **TR8 B** (`jung` 2.12, baseline judge **4.0**). Hold `plan`, `red`, and `green` identical.
- **Intervention:** Run `sheep-refactor` v2 (checklist + sensor findings from the offline trigger script) on each checkpoint.
- **Measurements:**
  1. **Blind `code-quality-judge` delta** (rubric `v1`, `Gemini 4 Neon (Medium)`) vs. original TR7 B (3.0) and TR8 B (4.0).
  2. **Smells resolved:** count of original judge-flagged smells actually eliminated.
  3. **Regression check:** `pnpm test:all` (×2), `pnpm typecheck`, `pnpm check`, and existing deliberate-break mutation score (must not drop).
  4. **Economics:** `refactor` v2 cost and active time vs. v1 baseline (\$0.23 / 1.5 min on TR7 B; \$0.19 / 1.1 min on TR8 B).
- **Estimated experiment cost:** ~\$0.45–\$0.70 total across both replays.
- **Decision gate:**
  - **Proceed to Phase 2** if blind judge improves by **≥ +0.5** on TR7 B (≥ 3.5) and **≥ +0.3** on TR8 B (≥ 4.3), with **0 regressions** and refactor cost ≤ \$0.35/run.
  - **Pivot / drop dedicated refactor** if `refactor` v2 still yields < +0.2 judge delta or introduces regressions—in which case shift cleanup to deterministic auto-fixers (`biome`, `knip`) + periodic GC (OpenAI pattern).

### Phase 2: Validate & Enable Conditional Trigger
- Run Stages A & B (offline historical replay + 7-mutation synthetic injection) at near-zero cost.
- Once recall ≥ 90% (100% on TR5–TR8), run **3 shadow-mode live runs** (1 small/clean task + 2 multi-file tasks) before enabling conditional skipping in Shinobu's orchestrator.
