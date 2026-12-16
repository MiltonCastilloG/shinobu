# Stage 4 — Test & Improve: Next Steps

Date: 2026-12-12  
Parent roadmap: [`docs/SHINOBU_NEXT_STEPS.md`](../../docs/SHINOBU_NEXT_STEPS.md)  
Hypothesis backlog: [`docs/future-tasks/SHINOBU_HYPOTHESIS.md`](../../docs/future-tasks/SHINOBU_HYPOTHESIS.md) · 3.0 architecture vision: [`docs/future-tasks/SHINOBU_3.0_VISION.md`](../../docs/future-tasks/SHINOBU_3.0_VISION.md)  
Refactor research: [`docs/future-tasks/REFACTOR_IN_AGENTIC_TDD_RESEARCH.md`](../../docs/future-tasks/REFACTOR_IN_AGENTIC_TDD_RESEARCH.md) *(Phase 1 shipped in `b38cc2f` and kept after TR10)*

## Current Baseline (TR1–TR10)

Summary of Shinobu 2.x (current baseline: **2.3** after TR10) vs Direct across both test cases ([Test Case 1 overview](overview.md), [Test Case 2 overview](../test-case-2/overview.md); blind LLM-judge scores by `code-quality-judge` on `Gemini 4 Neon (Medium)`, rubric `v1`):

- **Test Case 1 (`jung` 2.12 `analysis-queue`):**
  - Direct (TR3): \$0.95 · 3.9 min · LLM judge **4.0** (CQ 4.0 / Read 4.0) · red suite (1 failure)
  - A merged (TR5): \$1.85 · 9.9 min · LLM judge **4.3** (CQ 4.0 / Read 4.5) · green
  - B split (TR8): \$3.09 · 14.5 min · LLM judge **4.0** (CQ 4.0 / Read 4.0) · green · 1 missed old test
  - B split (TR9, `f87460b` → reverted in `a3245f7`): \$3.72 · 18.8 min · LLM judge **4.0** (CQ 4.0 / Read 4.0) · green · 1 missed old test
  - **B split (TR10, `b38cc2f` `refactor` v2):** **\$2.55 · 13.7 min · LLM judge 4.3 (CQ 4.5 / Read 4.0) · green · 0 missed old tests** *(kept)*
- **Test Case 2 (`jung` 5.2 `fiscal-profile-and-recipient-fields`):**
  - Direct (TR7): \$1.20 · 5.0 min · LLM judge **4.5** (CQ 4.5 / Read 4.5)
  - A merged (TR7): \$1.73 · 6.8 min · LLM judge **4.5** (CQ 4.5 / Read 4.5)
  - B split (TR7): \$2.97 · 14.4 min · LLM judge **3.0** (CQ 3.0 / Read 3.0)
  - Reference `20d37a6`: LLM judge **4.3** (CQ 4.5 / Read 4.0)

**Decision:** Keep both **A (merged)** and **B (split)**. Test one hypothesis at a time on B so each variable's effect on **LLM-judge quality** and **economics (cost & active time)** is measured cleanly.

---

## Ordered Experiment Sequence (one variable at a time)

### 1. H3 — Stage Recombination (`plan + red` merged)
- **Source:** [`SHINOBU_HYPOTHESIS.md`](../../docs/future-tasks/SHINOBU_HYPOTHESIS.md#h3--stage-recombination).
- **Why next:** Highest single economics lever for B. In TR8, `plan` (\$0.25) searched for `Tests to update` and then `red` started cold and spent \$1.60 / 490 s (32 searches) re-searching the repo and translating prose scenarios into tests.
- **Target:** Cut one full cold-start spawn and eliminate duplicated repo search (estimated **-\$0.40 to -\$0.70**, **-2 to -4 min**), while preserving independent test authorship before `green`.

### 2. Addition C — Compact codebase/seam map passed to `green`
- **Why next:** Attacks `green`'s cold-read cost (TR7 `green` spent \$0.87 re-reading the exact files `red` just read) and reduces missed shared components/helpers.
- **Shape:** Upfront test-authoring stage emits a concise map (`files, helpers, shared components, line anchors`) handed directly to `green`.
- **Target:** Cut `green`'s reading cost/time (estimated **-\$0.30 to -\$0.50**, **-1.5 to -2.5 min**) with neutral or positive quality impact.

### 3. H1 — Structural Contract Before Tests
- **Source:** [`SHINOBU_HYPOTHESIS.md`](../../docs/future-tasks/SHINOBU_HYPOTHESIS.md#h1--structural-contract-before-tests).
- **Why here:** Highest code-quality/architecture lever on multi-file tasks. Best validated on **Test Case 2 (`jung` 5.2 / TR7)** where seam/type/selector drift dropped B to **3.0** vs A/Direct **4.5**.
- **Target:** Eliminate API/type/mock/UI-seam mismatches (`SessionRow`, `fakeApi`, `analysisQueueIdle`, `database` param) and lift B's *Architecture & Fit* and *Correctness & Robustness* to **≥ 4.5/5**.

### 4. H2 (Deterministic Core & Narrow Oracle/UX Review) & H4 (Vertical-Slice Chunking at Scale)
- **Source:** [`SHINOBU_HYPOTHESIS.md`](../../docs/future-tasks/SHINOBU_HYPOTHESIS.md#h2--executable-tests-as-the-deterministic-core--source-of-truth) and [H4](../../docs/future-tasks/SHINOBU_HYPOTHESIS.md#h4--vertical-slice-chunking-scale).
- **H2:** Move mechanical checks (`test:all`, `check`, `typecheck`, no-`sleep` / no-suppression checks, old-test diff check) into deterministic harness gates and narrow `review` strictly to **oracle integrity + defensive edge cases/UX** (targeting *Correctness & Robustness* 4 → 5).
- **H4:** Now testable on [Test Case 3](../test-case-3/overview.md) (`1.9 + 1.10 three-scope-chat`, +1,350 lines across 20 files) once 2.3 A/B run on it.
