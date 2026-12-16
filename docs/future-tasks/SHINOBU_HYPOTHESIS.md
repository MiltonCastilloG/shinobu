# Shinobu Hypotheses (Post-2.3)

Date: 2026-12-14 *(originally 2026-12-10; updated after TR3–TR10, TC2, and TC3 Direct baseline)*  
Status: **living hypothesis backlog** (conceptual, non-binding — not a build plan).  
Current Baseline: **Shinobu 2.3** (flat Shinobu from [`SHINOBU_2.0.md`](../SHINOBU_2.0.md), plus 3 kept post-2.0 iterations: **2.1** fewer `And`/`But` scenarios & `green → red` handbacks [TR4]; **2.2** short plan format with `Tests to update` [TR8]; **2.3** `refactor` v2 Smell Audit + no-sleep/root-search `red` [TR10]).  
Evidence: [TC1 Overview](../../shinobu_test_runs/test-case-1/overview.md) (TR1–TR10) · [TC2 Overview](../../shinobu_test_runs/test-case-2/overview.md) (TR7) · [TC3 Overview](../../shinobu_test_runs/test-case-3/overview.md) (Direct baseline).  
Related Architecture Vision: [`SHINOBU_3.0_VISION.md`](SHINOBU_3.0_VISION.md) (decoupling the TDD workflow from worktrees & the Hub — tracked separately from TDD hypotheses).

---

## Where Shinobu 2.3 Stands Today

Across 10 test runs on TC1 (`jung 2.12`) and TC2 (`jung 5.2`), Shinobu has come down from **$17.43 / 57 min** (1.0) to **$2.55 / 13.7 min** in TR10 B (best split run yet: **4.5 Code Quality, 4.3 Overall, 13/15 deliberate breaks caught, 0 missed old test files, $0.00 handback**).

What the data now shows:
- **Quality & mutation coverage:** Shinobu B consistently catches far more deliberate breaks than Direct (TC1: 12–13/15 vs. Direct 8/15; on TC3's larger task, Direct caught only 9/18 breaks and scored 3.5 Overall). However, **Test Clarity & Maintainability** is still stuck at **3/5** (TR8, TR10), and B struggled on TC2 (**3.0 Overall** vs. Direct/A **4.5**).
- **Cost & time gap vs. Direct:** TR10 B is still ~2.7× Direct's cost (`$2.55` vs. `$0.95`) and ~3.5× its active time (`13.7 min` vs. `3.9 min`).
- **Where cost actually sits now:** `review` (`$0.19–$0.25`, 1.0–1.6 min) and `refactor` (`$0.17`, 1.4 min) are already cheap. The dominant cost centre in B is **`plan` + `red`** (~40–55% of total run cost).
- **Role collapse is real in Variant A:** In both TR5 A and TR7 A, the merged `build` sheep skipped test-first and refactor. A is cheaper (`$1.73` on TC2), but cannot be trusted to hold TDD discipline on its own.
- **Scale benchmark now exists:** TC3 (`jung 1.9 + 1.10 three-scope-chat`, +1,350 feature lines across 20 files) is ready with its Direct baseline (20.1 min, 24/27 reqs, 9/18 breaks, 3.5 Overall). Shinobu A and B have not run on TC3 yet.

---

## Hypothesis Summary

| Hypothesis | Primary Target | Secondary Target | Key Risk | Current Status (vs. 2.3) |
|---|---|---|---|---|
| **H1 — Structural Contract Before Tests** | Quality | Time & cost (less rework) | Premature lock-in of awkward shapes | Weakened on TC1 (0 handbacks in TR10); **open for TC2/TC3 scale** |
| **H2 — Executable Tests as Deterministic Core & Source of Truth** | Cost, time & test clarity | Quality (zero spec↔test drift) | Deterministic ceiling / reward hacking / lost legibility | **Strengthened** (value shifts from shrinking `review` to killing `spec → red` translation & raising Test Clarity) |
| **H3 — Stage Recombination (`plan` + `red`)** | Cost & time | Quality (less translation loss) | Heavy upfront step on ambiguous tasks; don't merge into `green` | **Strongly strengthened — Priority #1** (attacks the biggest remaining cost centre while avoiding A's role collapse) |
| **H4 — Vertical-Slice Chunking** | Quality (at scale) | Cost (fewer rework rounds) | Cold-start creep / cross-slice regressions | **Now testable on TC3** (watch TC3 A/B runs first) |

### Key Conceptual Tensions (Resolved)

- **Structure-first (H1) vs. Tests-as-truth (H2):** Sequential layers, not competitors. Structure, interfaces, and mocks define the *structural contract* (shapes and boundaries); tests define the *behavioral contract* (what those boundaries do), leaving internals free to evolve.
- **Human legibility vs. Tests replacing `spec.md` (H2):** Separate *why* (minimal human intent and constraints) from *what* (executable behavioral truth). Tests may **partially or completely replace `spec.md`**, keeping both paths open.
- **Deterministic offloading vs. the Deterministic Ceiling (H2):** Deterministic checks cannot catch wrong tests, reward hacking, or broken UX behind a green suite (TR2). Offloading does not remove AI/human review — it **refocuses** it strictly on oracle integrity and UX/product judgment.

---

## H1 — Structural Contract Before Tests

### Statement
Establishing a task's structural contract (module boundaries, public interfaces, and verified mock or fake seams) *before* behavioral tests are written yields **higher code quality** and **lower rework time and cost** by eliminating API guessing and red↔green contract mismatches.

### Conceptual Shape
Boundaries and test seams are settled first, before any internal logic is implemented. Behavioral tests then target those real shapes, leaving implementation free to build and refactor internals behind them.

### Predicted Impact
**Quality (primary):** cleaner boundaries and fewer brittle mocks. **Time & cost:** a small upfront overhead traded for fewer red↔green rework loops.

### Risks
Freezing awkward APIs before tests can exercise their ergonomics, over-specifying internals, or adding an extra handoff that costs more than it saves on medium tasks.

### Empirical Update (Post-TR10) & Signals in TC3
*Weakened on TC1:* 2.2's short plan format (which *removed* the Design section in favor of `Tests to update`) dropped `green → red` handbacks to **$0.00 in TR10 B**. On single-feature tasks, upfront structural contracts look unnecessary.  
*Still open on larger tasks:* TC2 B (TR7) scored **3.0 Code Quality** (vs. Direct/A 4.5) with a handback, and TC3 spans 20 files. *Strengthens* if TC3 B shows API-guessing churn, handbacks, or low Code Quality; *obsolete* if TC3 B stays clean with 2.3's short plan.

### Minimum Experiment
On TC2 (`jung 5.2`) or TC3 (`three-scope-chat`), A/B test Shinobu 2.3 B against B with an upfront structural contract. Compare contract mismatches, `green → red` handbacks, cost, and Code Quality.

---

## H2 — Executable Tests as the Deterministic Core & Source of Truth

### Statement
Making executable tests the canonical behavioral source of truth and live to-do list (**partially or completely replacing `spec.md`** as an open option) — while offloading mechanical verification to deterministic harness checks — yields **lower cost and time**, **higher Test Clarity**, and **zero spec↔test drift**, reserving AI turns for oracle integrity and UX judgment.

### Conceptual Shape
Failing tests define remaining work and passing tests define completion, removing parallel prose-to-scenario translation layers. Deterministic checks own mechanical gates (coverage, types, lint, suppressions, mock binding, regressions) at near-zero token cost. AI review focuses strictly on oracle integrity (catching weakened assertions, stand-in mocks, role collapse) and UX/product intent.

### Predicted Impact
**Cost & time (primary):** removes the `spec.md` → `red` translation layer and keeps context smaller. **Quality:** eliminates spec↔test drift and pushes Test Clarity above the current 3/5 ceiling. *(Bonus: also makes [Shinobu 3.0](SHINOBU_3.0_VISION.md) dramatically simpler by removing `current-task/spec.md` and `docs/archive/`.)*

### Risks
Silent UX or intent failures behind a 100% green suite, reward hacking or role collapse, weaker human alignment if intent is not kept legible, and token burn from unbounded retries on noisy stack traces.

### Empirical Update (Post-TR10)
In 2.3, `review` is already cheap (`$0.19–$0.25`), so shrinking `review` alone won't move total cost much. The bigger H2 upside now is **eliminating prose-to-test duplication** (synergizing with H3) and **improving test clarity/oracle strength** where 2.3 is stuck at 3/5.

### Minimum Experiment
Holding 2.3 B's other rules constant, A/B test `spec.md` + `red` + `review` against executable tests as the canonical behavioral contract (minimal intent header, no scenario prose duplication) + narrowed oracle/UX `review`. Compare cost, time, Test Clarity, and escaped UX defects.

---

## H3 — Stage Recombination

### Statement
Merging adjacent pipeline stages whose boundary adds cold-start and translation overhead without genuine independence — specifically merging `plan` and `red` so planning outputs executable failing tests directly — yields **lower cost and active time** and **less spec-to-test translation loss**, while still preserving independent test authorship before `green`.

### Conceptual Shape
Instead of paying one full spawn to write prose scenarios in `spec.md` and a second to translate them into failing tests, the upfront stage settles the contract and writes the executable failing tests directly (with `Tests to update` handled in the same pass), handing a ready-to-satisfy failing test suite straight to `green`.

### Predicted Impact
**Cost & time (primary):** cuts a full cold-start spawn (~$0.35–$0.54 and 1–2 min) and eliminates a redundant codebase read + translation pass. **Quality:** fewer dropped clauses between planning and test authoring, while avoiding Variant A's proven role collapse (skipping test-first and refactor in TR5 A and TR7 A).

### Risks
Making the upfront step too heavy on ambiguous tasks; or over-merging (collapsing test authorship into `green`, which TR5 A / TR7 A already showed causes role collapse).

### Empirical Update (Post-TR10)
**Strongly strengthened.** In TR10 B (`$2.55` total), `plan` + `red` accounts for roughly half of total cost, while `refactor` (`$0.17`) and `review` (`$0.19`) are already lean. H3 is the single cleanest lever left to push B's cost closer to Direct without sacrificing independent tests.

### Minimum Experiment
On TC1 (`jung 2.12`) and TC2 (`jung 5.2`), A/B test Shinobu 2.3 B (`plan → red → green → refactor → review`) against merged `(plan + red) → green → refactor → review`. Compare spawn count, total cost, active time, Test Clarity, and Overall score.

---

## H4 — Vertical-Slice Chunking (Scale)

### Statement
On larger multi-capability tasks where 2.3's single-shot passes suffer context dilution, partitioning work into **coherent vertical slices** anchored to a shared whole-task contract yields **higher code quality** and **fewer rework rounds** than either 1.0's per-case loop or 2.3's all-in-one pass.

### Conceptual Shape
Scale-triggered partitioning (not used on small/medium tasks): an upfront whole-task contract defines shared boundaries, and 2–3 coherent vertical slices are built cleanly against it, each gated by full-suite regression checks.

### Predicted Impact
**Quality (primary):** sustained focus and design coherence on large tasks without 1.0's cross-case blindness. **Cost & time:** lower rework on large tasks, though counterproductive on small tasks where chunking adds unnecessary spawns.

### Risks
Cold-start creep back toward 1.0 if slices are too fine, and cross-slice regressions if slices lack a shared contract and full-suite gate.

### Empirical Update (Post-TR10) & Signals in TC3
**TC3 (`1.9 + 1.10 three-scope-chat`, +1,350 lines, 20 files) is the exact 2–3× benchmark H4 was waiting for.** Watch the upcoming TC3 Shinobu A & B runs: *strengthens* if single-shot `red`, `green`, or `build` dilutes on later requirements or needs multiple rework rounds; *weakens* if 2.3's single-shot pass handles TC3 cleanly.

### Minimum Experiment
On TC3 (`three-scope-chat`), A/B test Shinobu 2.3's all-in-one pass against 2–3 coherent vertical slices under a shared upfront contract. Compare requirement coverage, probe/break scores, rework rounds, and cost.

---

## Potential Composition (If Hypotheses Hold)

```text
Thin Intent (human why) → [Optional Structural Contract (H1)] + Executable Failing Tests (H2 + H3)
  → Implementation (single-shot, or vertical slices via H4 on TC3+ scale)
    → Refactor v2 (Smell Audit) → Deterministic Gates + Narrow Oracle/UX Review (H2)
```

*(And once this loop stabilizes, [Shinobu 3.0](SHINOBU_3.0_VISION.md) extracts it as a standalone, workspace-agnostic skill/plugin separate from the Hub and worktrees.)*

---

## Considered and Dropped

- **Refactor combined with review** (2026-12-11): one agent would tidy the code, judge it and approve its own fixes. The saving is small (`refactor` is only `$0.14–$0.17` in TR10), and the quality risk is too high: a second review in the same session found fewer errors than a fresh one (F1 21.7% vs. 28.6%, [Song 2026](https://arxiv.org/abs/2603.12123), abstract only), and agents fixing review findings sometimes broke working code ([Imbue 2026](https://imbue.com/blog/2026-04-29-how-ai-code-review-can-make-correct-code-worse), vendor blog).
- **Many tiny `red` cases (31 vs. 8–9)** (tested in TR9, 2026-12-12, reverted in `a3245f7`): cost `+$0.57` more with no improvement in Overall (4.0) or Test Clarity (3/5). Kept only the no-`sleep` and root-search rules.

---

## External Grounding

- **Layered Truth & SDD Taxonomy:** Birgitta Böckeler (Thoughtworks / `martinfowler.com`), *"Understanding Spec-Driven Development"* (Spec-First vs. Spec-Anchored vs. Spec-As-Source).
- **Harness Engineering:** OpenAI (*"Harness engineering: leveraging Codex in an agent-first world"*) and Birgitta Böckeler (*"Harness Engineering for Coding Agent Users"*) — deterministic vs. inferential sensors.
- **Agentic TDD:** Kent Beck (*"Augmented Coding"*) and Simon Willison (*"Agentic Engineering Patterns: Red/Green TDD"*).
- **Reward Hacking & Escalation:** Anthropic reward-hacking research; *ImpossibleBench / SpecBench* on immutable oracles and sanctioned contract-mismatch escalation.

---

## Testing Priority (Ease × Potential Payoff, Post-2.3)

| Priority | Hypothesis | Ease | Potential Payoff | Why |
|---|---|---|---|---|
| **1** | **H3 (`plan` + `red`)** | Very high | **High** | Cheapest test possible; directly attacks the #1 remaining cost centre (`plan` + `red` ≈ 50% of TR10 B), preserves independent tests (avoiding A's role collapse), and serves as a low-cost probe into H2. |
| **2** | **H4 (Chunking on TC3)** | Medium | **High on TC3+ scale** | TC3 is already built with its Direct baseline. Run 2.3 B on TC3 first; if single-shot dilutes, H4 immediately becomes the main quality lever for large tasks. |
| **3** | **H2 (Tests as Source of Truth)** | Low–Medium | **High** | Moves cost, drift, and Test Clarity (stuck at 3/5) together — and unlocks a nearly stateless [Shinobu 3.0](SHINOBU_3.0_VISION.md). Best tested right after or alongside H3. |
| **4** | **H1 (Structural Contract First)** | High | Conditional | Weakened on TC1 (0 handbacks in TR10 B). Only worth testing if TC3 B (or a TC2 B replay with 2.3) shows API-guessing or contract-mismatch churn. |
