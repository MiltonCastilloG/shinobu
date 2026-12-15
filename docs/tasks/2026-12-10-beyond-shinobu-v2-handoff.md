# Exploration handoff: Beyond Shinobu 2.0 (working hypotheses)

**For:** a fresh exploration session focused on examining future ideas *beyond* Shinobu 2.0 and turning them into a hypothesis-driven research document: `docs/future-tasks/BEYOND_SHINOBU_V2.md`.

**Hard boundary:** **Do not modify Shinobu 2.0** (`docs/SHINOBU_2.0.md`, `docs/SHINOBU_2.0_TASKS.md`, `docs/tasks/2026-12-10-shinobu-2.0-orchestrator-handoff.md`, or any runtime files). 2.0 is intentionally scoped as-is for its comparative test run (Direct vs Variant A vs Variant B). This session is strictly forward-looking.

---

## Read first

1. This file.
2. [`docs/SHINOBU_2.0.md`](../SHINOBU_2.0.md): the 2.0 baseline (flat Shinobu, `spec.md` + `log.md`, Variant A `build` vs Variant B `red → green → refactor`). Pay special attention to the trade-offs table ("A vs B at a glance") — several seeds below attack risks already visible there (such as `red` guessing APIs before they exist).
3. Only as needed for empirical grounding: [`docs/TEST_RUNS/TEST_RUN_1_ANALYSIS.md`](../../shinobu_test_runs/test-case-1/test_runs/case-1-test-1/CASE_1_TEST_1_ANALYSIS.md) and [`docs/TEST_RUNS/TEST_RUN_2_ANALYSIS.md`](../../shinobu_test_runs/test-case-1/test_runs/case-1-test-2/CASE_1_TEST_2_ANALYSIS.md) (where cost, time, and quality actually went in 1.0).

---

## Seed ideas (fluid — do not treat as fixed)

The owner has four rough ideas for a future version (2.x / 3.0). **These are hypotheses, not requirements.** Some overlap and may collapse into one stronger hypothesis; others may split, conflict, or turn out not worth testing once examined. Challenge them, find their tensions, and reshape them with the owner before writing the final doc.

### Seed 1 — Structure / mock skeleton before tests
- **Idea:** Establish the module/interface/mock structure *before* `red` writes tests, so tests are written against real shapes instead of guessing APIs that don't exist yet. `green` and `refactor` then work from that same structure.
- **Working theory:** Improves **code quality** and potentially **time spent** (less rework and contract mismatch between `red` and `green`).
- **Angles to examine:**
  - What exactly is "mock structure" here — type/interface stubs, module boundaries, test fixtures/fakes, or an executable contract layer?
  - Who creates it (`plan`, a dedicated thin step, or the user + Shinobu), and how do we avoid over-specifying implementation internals before tests exist?
  - How does this interact with 2.0's Variant B risk ("red guesses APIs before they exist")?

### Seed 2 — Offload AI processing to tests
- **Idea:** Tests are deterministic and cheap; LLM turns and subagent invocations are slow and expensive. Shift as much verification, coordination, and "thinking" as possible out of AI prompts/subagents and into the test suite itself.
- **Working theory:** Primarily improves **time and cost** (fewer tokens, fewer spawns, less LLM-as-judge work).
- **Angles to examine:**
  - Which work currently done by sheep (`review`, coverage verification, mock-binding checks, contract checks, progress tracking) can be expressed as deterministic tests or test-runner output?
  - Where does deterministic testing hit a hard ceiling (product intent, UX judgment, architectural cleanliness)?
  - Could a richer test harness shrink or simplify `review` without losing quality?

### Seed 3 — Tests as the single source of truth (Test-Driven vs Spec-Driven)
- **Idea:** Related to Seed 2 (may merge with it or become the framing umbrella). Just as Spec-Driven Development makes a spec the source of truth, make **executable tests** the definition, the live to-do list, and the source of truth for the task.
- **Working theory:** Improves **time, quality, and cost** by removing translation layers and drift between spec prose, scenario lists, and test code.
- **Angles to examine:**
  - How do you settle product/UX requirements with a human in conversation and still land on tests as the canonical source of truth?
  - What happens to `spec.md` — does it disappear, shrink to a 5-line intent header, or become derived from/embedded in the tests?
  - How do tests act as the live to-do list without re-introducing 1.0's per-case cold-start tax?
  - Tension check: how does "tests as source of truth" interact with Seed 1 ("structure/mocks before tests")?

### Seed 4 — Scenario chunking and alternative stage groupings
- **Idea:** 2.0 only compares two extremes: one `red` for all scenarios (Variant B) vs one `build` for everything (Variant A). We haven't explored intermediate or recombined shapes:
  - Chunking scenarios into coherent vertical slices / groups for better context focus and quality.
  - Merging `red` into `plan` / `spec` (so planning outputs executable failing tests directly).
  - Other combinations (e.g., skeleton + `red` together, or chunked `build` against a shared skeleton/test suite).
- **Working theory:** Improves **quality** at minimum (and potentially cost if cleaner context prevents rework rounds).
- **Angles to examine:**
  - What is the sweet spot between 1.0's 1-case-per-spawn (too many cold starts, no whole-task shape) and 2.0's all-cases-in-one-spawn (risk of context dilution on larger tasks)?
  - If `red` merges into `plan`/`spec`, how does that connect to Seeds 1 and 3?
  - What task size triggers chunking vs staying single-shot?

---

## How to run this session

1. **Explore and challenge first (interactive).** Walk through the four seeds with the owner. Ask sharp questions to surface overlaps (e.g. Seeds 2 + 3, or Seeds 1 + 3 + 4), trade-offs, and hidden assumptions. Don't lock into the 1–4 numbering if 2 or 3 unified hypotheses are cleaner.
2. **Design for hypothesis-driven development.** For each surviving hypothesis, define:
   - **Statement:** clear, falsifiable claim (what changes and why).
   - **Mechanism:** what it actually looks like in the workflow (at a conceptual level — not a full implementation spec).
   - **Predicted impact:** quality, time, cost (and which metric is the primary target).
   - **Risks & failure modes:** how it could backfire (e.g. cold-start creep, brittle mocks, illegible test-specs).
   - **Signals to watch in 2.0's Test Run:** what observations from 2.0's comparative run (Direct vs A vs B) would strengthen, weaken, or obsolete this hypothesis.
   - **Minimum experiment:** the smallest controlled A/B comparison that would prove or disprove it after 2.0.
3. **Yield `docs/future-tasks/BEYOND_SHINOBU_V2.md`.** Keep it crisp, structured, and non-binding — a living hypothesis backlog, not a build plan.

---

## Done when

- The owner and agent have converged on the consolidated set of hypotheses (merged/split/reframed as needed).
- `docs/future-tasks/BEYOND_SHINOBU_V2.md` is written, with each hypothesis tied to falsifiable predictions, signals to watch in 2.0's test run, and a minimal future experiment.
- Zero changes to Shinobu 2.0 files or runtime code.
