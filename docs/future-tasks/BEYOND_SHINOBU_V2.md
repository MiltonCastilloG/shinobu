# Beyond Shinobu 2.0: Working Hypotheses

Date: 2026-12-10  
Status: **living hypothesis backlog** (conceptual, non-binding — not a build plan).  
Baseline: [`SHINOBU_2.0.md`](../SHINOBU_2.0.md) (Direct vs. Variant A `build` vs. Variant B `red → green → refactor`).  
Evidence: [`TEST_RUN_1_ANALYSIS.md`](../../shinobu_test_runs/test-case-1/test_runs/test-run-1/TEST_RUN_1_ANALYSIS.md), [`TEST_RUN_2_ANALYSIS.md`](../../shinobu_test_runs/test-case-1/test_runs/test-run-2/TEST_RUN_2_ANALYSIS.md).

---

## Purpose

Shinobu 2.0 is fixed as-is for Test Run 3 (TR3). This document tracks **high-level, falsifiable hypotheses** for what could come next: *if a given property were in place — regardless of implementation — what would it yield in quality, time, and cost, where could it backfire, and what TR3 signal would justify testing it?*

| Hypothesis | Primary Target | Secondary Target | Key Risk |
|---|---|---|---|
| **H1 — Structural Contract Before Tests** | Quality | Time & cost (less rework) | Premature lock-in of awkward shapes |
| **H2 — Executable Tests as Deterministic Core & Source of Truth** | Cost & time | Quality (zero spec↔test drift) | Deterministic ceiling / reward hacking / lost legibility |
| **H3 — Stage Recombination** | Cost & time | Quality (less translation loss) | Loss of independence / role collapse |
| **H4 — Vertical-Slice Chunking** | Quality (at scale) | Cost (fewer rework rounds) | Cold-start creep / cross-slice regressions |

### Key Conceptual Tensions (Resolved)

- **Structure-first (H1) vs. Tests-as-truth (H2):** Sequential layers, not competitors. Structure, interfaces, and mocks define the *structural contract* (shapes and boundaries); tests define the *behavioral contract* (what those boundaries do), leaving internals free to evolve.
- **Human legibility vs. Tests replacing `spec.md` (H2):** Separate *why* (minimal human intent and constraints) from *what* (executable behavioral truth). Tests may **partially or completely replace `spec.md`**, keeping both paths open.
- **Deterministic offloading vs. the Deterministic Ceiling (H2):** Deterministic checks cannot catch wrong tests, reward hacking, or broken UX behind a green suite (TR2). Offloading does not remove AI/human review — it **shrinks and refocuses** it strictly on oracle integrity and UX/product judgment.

---

## H1 — Structural Contract Before Tests

### Statement
Establishing a task's structural contract (module boundaries, public interfaces, and verified mock or fake seams) *before* behavioral tests are written yields **higher code quality** and **lower rework time and cost** by eliminating API guessing and red↔green contract mismatches.

### Conceptual Shape
Boundaries and test seams are settled first, before any internal logic is implemented. Behavioral tests then target those real shapes, leaving implementation free to build and refactor internals behind them.

### Predicted Impact
**Quality (primary):** cleaner boundaries and fewer brittle mocks (e.g., TR2's unresolved `@hono/node-server` mock). **Time & cost:** a small upfront overhead traded for fewer red↔green rework loops.

### Risks
Freezing awkward APIs before tests can exercise their ergonomics, over-specifying internals, or adding an extra handoff that costs more than it saves on small tasks.

### Signals in TR3
*Strengthens* if Variant B shows API-guessing churn or review bounces findings back to `red` over contract or mock mismatches. *Weakens* if `plan`'s prose `Design` notes already align `red` and `green`. *Made obsolete* if Variant A matches or beats Variant B on quality at lower cost.

### Minimum Experiment
On a cross-module or async task (`jung` 2.12 scale), A/B test 2.0 Variant B against Variant B with an upfront structural contract. Compare contract mismatches, findings routed to `red`, rework rounds, cost, and code quality.

---

## H2 — Executable Tests as the Deterministic Core & Source of Truth

### Statement
Making executable tests the canonical behavioral source of truth and live to-do list (**partially or completely replacing `spec.md`** as an open option) — while offloading mechanical verification and coordination to deterministic harness checks — yields **lower cost and time** and **equal or higher quality**. It eliminates spec↔test drift and reserves AI turns for judgment above the deterministic ceiling.

### Conceptual Shape
Failing tests define remaining work and passing tests define completion, removing parallel prose-to-scenario translation layers. Deterministic checks own mechanical gates (coverage, types, lint, suppressions, mock binding, and regressions) at near-zero token cost. AI and human review narrows to oracle integrity (catching weakened assertions, stand-in mocks, and role collapse) and UX or product intent. A sanctioned escalation path lets the implementer flag contract mismatches rather than gaming tests.

### Predicted Impact
**Cost & time (primary):** fewer LLM turns, smaller context, instant deterministic feedback, and a much cheaper review pass. **Quality:** zero spec↔scenario↔test drift, provided above-ceiling review catches bad or gamed tests.

### Risks
Silent UX or intent failures behind a 100% green suite, reward hacking or role collapse, weaker human alignment if intent is not kept legible, and token burn from unbounded retries on noisy stack traces.

### Signals in TR3
*Strengthens* if `review` spends significant tokens on mechanical checks, spec-to-test drift still appears, or orchestration and review cost stays far above the Direct session. *Weakens* if `review`'s value is overwhelmingly UX and intent judgment and mechanical overhead is already negligible.

### Minimum Experiment
Holding the winning 2.0 build mode constant, A/B test 2.0 (`spec.md` + full `review`) against a variant with executable tests as the canonical behavioral contract (minimal or no `spec.md`), deterministic mechanical gates, and narrowed oracle-and-UX `review`. Compare cost, time, review share, spec↔test drift, and escaped UX defects.

---

## H3 — Stage Recombination

### Statement
Merging adjacent pipeline stages whose boundary adds cold-start and translation overhead without genuine independence — most notably merging `plan` and `red` so planning outputs executable failing tests directly — yields **lower cost and active time** and **less spec-to-test translation loss**, while still preserving independent test authorship before implementation.

### Conceptual Shape
Instead of paying one full spawn to write prose scenarios and a second to translate them into failing tests, the upfront stage produces the executable failing tests directly (and optionally the structural contract from H1), handing a ready-to-satisfy test suite straight to implementation.

### Predicted Impact
**Cost & time (primary):** cuts a full cold-start spawn and eliminates a redundant handoff. **Quality:** fewer dropped clauses between planning and test authoring.

### Risks
Merging too aggressively (e.g., collapsing test authorship into implementation) reintroduces Variant A's role-collapse risk; combining planning with test writing could also make the upfront step too heavy on ambiguous tasks.

### Signals in TR3
*Strengthens* if 2.0's `plan → red` handoff behaves like mechanical translation with little independent value added. *Weakens* if a separate `red` catches genuine spec ambiguities that `plan` missed.

### Minimum Experiment
On the standard TR3 task (`jung` 2.12), A/B test 2.0's `plan → red → green` against merged `(plan + failing tests) → green`. Compare spawn count, total cost, active time, and test quality.

---

## H4 — Vertical-Slice Chunking (Scale)

### Statement
On larger multi-capability tasks where 2.0's single-shot passes suffer context dilution, partitioning work into **coherent vertical slices** anchored to a shared whole-task contract yields **higher code quality** and **fewer rework rounds** than either 1.0's per-case loop or 2.0's all-in-one pass.

### Conceptual Shape
Scale-triggered partitioning (not used on small tasks): an upfront whole-task contract defines shared boundaries, and 2–3 coherent vertical slices are built cleanly against it, each gated by full-suite regression checks.

### Predicted Impact
**Quality (primary):** sustained focus and design coherence on large tasks without 1.0's cross-case blindness. **Cost & time:** lower rework on large tasks, though counterproductive on small tasks where chunking adds unnecessary spawns.

### Risks
Cold-start creep back toward 1.0 if slices are too fine, and cross-slice regressions if slices lack a shared contract and full-suite gate.

### Signals in TR3
*Strengthens* if single-shot `red`, `green`, or `build` degrades on later scenarios or requires multiple rework rounds to stabilize. *Weakens* if all-in-one passes remain crisp and coherent across realistic task sizes.

### Minimum Experiment
On a deliberately larger multi-capability task (2–3× `jung` 2.12), A/B test 2.0's all-in-one pass against 2–3 coherent vertical slices under a shared upfront contract. Compare defect rate, rework rounds, and cost per passing requirement.

---

## Potential Composition (If All Four Hold)

```
Thin Intent (human why) → Structural Contract (H1) + Executable Tests (H2, merged with plan via H3)
  → Implementation (single-shot, or vertical slices via H4 on large tasks)
    → Deterministic Gates (H2) → Narrow Oracle/UX Review (H2)
```

---

## Considered and Dropped

- **Refactor combined with review** (2026-12-11): one agent would tidy the code, judge it and approve its own fixes. The saving is small, and the quality risk is too high: a second review in the same session found fewer errors than a fresh one (F1 21.7% vs. 28.6%, [Song 2026](https://arxiv.org/abs/2603.12123), abstract only), and agents fixing review findings sometimes broke working code ([Imbue 2026](https://imbue.com/blog/2026-04-29-how-ai-code-review-can-make-correct-code-worse), vendor blog).

---

## External Grounding

- **Layered Truth & SDD Taxonomy:** Birgitta Böckeler (Thoughtworks / `martinfowler.com`), *"Understanding Spec-Driven Development"* (Spec-First vs. Spec-Anchored vs. Spec-As-Source).
- **Harness Engineering:** OpenAI (*"Harness engineering: leveraging Codex in an agent-first world"*) and Birgitta Böckeler (*"Harness Engineering for Coding Agent Users"*) — deterministic vs. inferential sensors.
- **Agentic TDD:** Kent Beck (*"Augmented Coding"*) and Simon Willison (*"Agentic Engineering Patterns: Red/Green TDD"*).
- **Reward Hacking & Escalation:** Anthropic reward-hacking research; *ImpossibleBench / SpecBench* on immutable oracles and sanctioned contract-mismatch escalation.

---

## Testing Priority (Ease × Potential Payoff)

| Priority | Hypothesis | Ease | Potential Payoff | Why |
|---|---|---|---|---|
| **1** | **H3** | Very high | Medium–High | Cheapest test possible (one routing tweak on the same TR3 task), cuts a full spawn immediately, and doubles as a low-cost probe into H2 by testing whether failing tests can replace prose scenarios. |
| **2** | **H2** | Low–Medium | **Highest** | The only bet that moves cost, time, and quality together (shrinking `review`, killing spec↔test drift). Test incrementally after TR3's token breakdown shows where remaining cost actually sits. |
| **3** | **H1** | High | Conditional *(High if B struggles; ~Zero if A wins)* | Easy A/B on the same TR3 task, but strictly TR3-gated: run if Variant B shows API-guessing or mock churn; skip if Variant A wins or prose `Design` notes already suffice. |
| **4** | **H4** | Low | High only at scale | Requires a 2–3× larger benchmark task to trigger. Defer until 2.0's single-shot passes actually hit context dilution. |
