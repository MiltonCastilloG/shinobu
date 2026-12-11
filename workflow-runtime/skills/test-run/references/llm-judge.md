# Code quality & readability — LLM-as-a-Judge rubric (`v1`)

Used by the `code-quality-judge` agent (`workflow-runtime/agents/code-quality-judge.md`) during every test run. Designed from Confident AI's LLM-as-a-Judge principles:

- **Method:** single-output, **referenceless G-Eval** on a **1–5 scale** (coarse enough for reliable LLM scoring, comparable across single-arm runs and across tasks).
- **Optional (only if the user explicitly asks):** **blind, position-swapped pairwise comparison** on multi-arm runs — each pair `(X, Y)` judged in both orders `(X, Y)` and `(Y, X)`, declaring a winner only when both orders agree. Off by default.
- **Separation of tasks:** the judge sees **only** the task text/spec and anonymized diffs (plus any new untracked files). It never sees transcripts, costs, timings, arm names (`Direct`, `A`, `B`, `Shinobu`), commit messages that name the arm, or `log.md`.

---

## 1. Anonymization (caller's job before invoking the judge)

Before handing diffs to `code-quality-judge`:

1. Assign opaque labels (`Candidate 1`, `Candidate 2`, …) in a randomized order and keep the mapping private until after the judge finishes.
2. Strip or mask arm identifiers from filenames, branch names, and comments where practical (e.g., rename `tests/fiscal-profile-tr7a.test.tsx` → `tests/fiscal-profile-candidate.test.tsx` in the diff copy sent to the judge).
3. Include **both** tracked diffs and new untracked files (feature code + tests) so the judge sees the whole deliverable.
4. Do **not** include `current-task/`, `spec.md`'s Design/Scenarios, `log.md`, transcripts, cost/time tables, or probe/break results.

---

## 2. Primary scoring: Referenceless G-Eval (1–5)

Evaluate **one candidate at a time**. For each of the four dimensions below, work through its chain-of-thought steps **first**, cite concrete files/lines from the diff, and **only then** assign an integer score from **1 to 5**.

### Anti-bias rules (apply to every dimension)

- **More is NOT better:** never reward longer diffs, extra abstractions, extra files, or verbose tests. A concise, idiomatic 200-line change beats a sprawling 600-line one.
- **Evidence required:** every score must cite specific files and symbols/lines from the diff. Do not guess behavior outside the diff.
- **No partial credit for style-only churn:** unrequested edits to unrelated files or existing tests count against Architecture & Fit or Test Readability.

### Dimension 1 — Code Quality: Architecture & Fit (1–5)

*Evaluation steps (reason through before scoring):*
1. Do new modules, routes, queries, and components follow the repository's existing patterns and boundaries?
2. Is logic placed in the right layer (no duplicated helpers, no business rules leaked into UI/routes, no compensating patches for side effects introduced by the change)?
3. Are changes scoped cleanly to the task without unnecessary churn or out-of-scope edits?

*Anchors:*
- **5:** Idiomatic fit throughout; reuses existing helpers/patterns cleanly; zero out-of-scope churn or hacks.
- **4:** Clean fit with only minor blemishes (e.g. one small duplicated helper or minor suboptimal placement).
- **3:** Functional and mostly aligned, but introduces noticeable duplication, awkward boundaries, or unnecessary edits.
- **2:** Significant architectural friction (compensating patches, broken contracts, or misplaced responsibilities).
- **1:** Ignores codebase conventions or introduces structural damage.

### Dimension 2 — Code Quality: Correctness & Robustness (1–5)

*Evaluation steps (reason through before scoring):*
1. Does the diff handle edge cases, validation, empty/null states, and error paths safely (no silent data loss or swallowed errors)?
2. Are types, DB constraints/migrations, concurrency/state transitions, and security/privacy invariants (e.g. encryption at rest, no PII in errors) sound in the code shown?
3. Are there visible bugs or fragile assumptions in the diff?

*Anchors:*
- **5:** Rock-solid edge-case and error handling; no visible defects or fragile assumptions.
- **4:** Sound overall with at most one minor edge-case gap or non-critical rough edge.
- **3:** Main path works, but misses meaningful edge cases or has a moderate defect.
- **2:** Clear correctness/robustness bugs (e.g. silent data corruption, unsafe state handling, missing guards).
- **1:** Fundamentally broken or unsafe.

### Dimension 3 — Readability: Clarity & Simplicity (1–5)

*Evaluation steps (reason through before scoring):*
1. Are names (files, functions, variables, types) clear, consistent, and self-explanatory?
2. Are functions and components well-scoped with straightforward control flow (no deep nesting, tangled state, or bloated monoliths)?
3. Is the code concise and easy for a human maintainer to understand on first read?

*Anchors:*
- **5:** Effortless to read; crisp naming, clean decomposition, high signal-to-noise.
- **4:** Easy to follow; at most one slightly long function/component or minor naming inconsistency.
- **3:** Readable with some effort; noticeable verbosity, inline bloat, or uneven naming.
- **2:** Hard to follow; tangled control flow, over-abstraction, or wall-of-code functions.
- **1:** Opaque or confusing to read.

### Dimension 4 — Readability: Test Clarity & Maintainability (1–5)

*Evaluation steps (reason through before scoring):*
1. Do the tests read clearly as behavioral specifications (clear titles, Arrange–Act–Assert flow, minimal boilerplate)?
2. Do tests assert real user/API behavior rather than brittle implementation details or fixed sleeps?
3. Are changes to existing test files minimal, justified, and clean (no weakened assertions)?

*Anchors:*
- **5:** Crisp, idiomatic tests that read like a spec; zero brittle hacks or needless churn to existing tests.
- **4:** Clear and maintainable tests with minor verbosity or a small amount of boilerplate.
- **3:** Understandable tests, but verbose, repetitive, or partly coupled to implementation details / unnecessary existing-test edits.
- **2:** Hard to read, fragile (e.g. arbitrary sleeps, heavy mocking of internals), or weakens existing tests.
- **1:** Missing, unreadable, or actively misleading tests.

### Derived summary scores (arithmetic only — never re-scored by hand)

- **Code Quality (1–5):** `(Architecture & Fit + Correctness & Robustness) / 2` (1 decimal place)
- **Readability (1–5):** `(Clarity & Simplicity + Test Clarity & Maintainability) / 2` (1 decimal place)
- **Overall (1–5):** mean of all 4 dimensions (1 decimal place)

---

## 3. Optional: Position-swapped pairwise comparison (off by default)

Run **only if the user explicitly requests pairwise comparison** on a multi-arm run for the same task. After scoring each candidate individually:

1. For each unordered pair `{X, Y}`:
   - **Pass A:** evaluate `(First = X, Second = Y)` → pick `First`, `Second`, or `Tie` with a 1–2 sentence reason focused on code quality & readability.
   - **Pass B:** evaluate `(First = Y, Second = X)` → pick `First`, `Second`, or `Tie`.
2. **Reconcile:**
   - Same candidate wins in both Pass A and Pass B → **Winner: `<candidate>`**.
   - Opposite winners or either pass is a tie → **Tie (position-sensitive or equivalent)**.

---

## 4. Required output format

Return markdown in this exact shape so the test-run orchestrator can drop it directly into `§3.5` of `TEST_RUN_N.md` (after de-anonymizing the candidate labels):

```markdown
### 3.5 Code quality & readability (LLM judge)

Judge: `<model>` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes

| Dimension | Candidate 1 | Candidate 2 | … |
|---|---:|---:|---:|
| Architecture & Fit (1–5) | | | |
| Correctness & Robustness (1–5) | | | |
| **Code Quality (avg)** | | | |
| Clarity & Simplicity (1–5) | | | |
| Test Clarity & Maintainability (1–5) | | | |
| **Readability (avg)** | | | |
| **Overall (avg)** | | | |

**Reasoning & evidence:**
- **Candidate 1:** … (cite files/lines for each dimension)
- **Candidate 2:** …
```

*(Include the pairwise table below only when the user explicitly requested pairwise comparison.)*

```markdown
**Pairwise (position-swapped, optional):**
| Pair | Pass A (X, Y) | Pass B (Y, X) | Verdict | Why |
|---|---|---|---|---|
| Candidate 1 vs Candidate 2 | | | | |
```
