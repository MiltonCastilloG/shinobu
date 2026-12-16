# Code quality & readability — LLM-as-a-Judge rubric (`v2`)

Used by the `code-quality-judge` agent (`workflow-runtime/agents/code-quality-judge.md`) during every test run. Designed from Confident AI's LLM-as-a-Judge principles:

- **Method:** single-candidate, **referenceless G-Eval** on an **integer 1–5 scale** per dimension.
- **Single-candidate isolation (default):** judge **one candidate per fresh agent** (one diff + `task.md`). Never put two candidates in the same prompt for absolute scoring — pairing candidates causes cross-candidate contrast drift.
- **3-sample repeatability:** judge each candidate **3 times** in fresh agents and report the **mean and range** (e.g. `4.0 (3.8–4.3)`). Averaging 3 integer samples provides smooth resolution (`0.33` per dimension, `0.08` Overall) without unanchored half-points.
- **Optional head-to-head comparison:** **blind, position-swapped pairwise comparison** on multi-arm runs — each pair `(X, Y)` judged in both orders `(X, Y)` and `(Y, X)` in fresh agents, declaring a winner only when both orders agree. Off by default unless requested.
- **Separation of tasks:** the judge sees **only** `task.md`, one anonymized diff (plus read-only `co/base` for context), and never sees transcripts, costs, timings, arm names (`Direct`, `A`, `B`, `Shinobu`), commit messages that name the arm, or `log.md`.

---

## 1. Anonymization & bundle prep (caller's job before invoking the judge)

Use `python3 shinobu_test_runs/harness/harness.py judge-prep <run> <arm> [--anchor <diff>[:<label>]]` rather than hand-built `sed` pipelines:

1. Build each candidate diff from `co/<arm>` excluding `current-task/` and `docs/` (including new files via the arm's commit in `co/<arm>`).
2. Mask run/arm suffixes cleanly (including trailing separators so `three-scope-chat-tr11c3b.test.tsx` → `three-scope-chat.test.tsx`) and fail if any run/arm/sheep name or seam remains.
3. Assign opaque labels (`Candidate 1`, `Candidate 2`, …) in randomized order, save `mapping.json` privately, and generate one single-candidate prompt per candidate.
4. Record the authoritative judge model (as shown in the tool UI), effort, and date in `meta.json`. The judge itself is read-only and cannot know its host UI label.

---

## 2. Primary scoring: Referenceless G-Eval (integer 1–5)

Evaluate **one candidate in isolation**. For each of the four dimensions below, work through its evaluation steps **first**, list every defect in **quote-before-claim** format, and **only then** assign an **integer score from 1 to 5**.

### Anti-bias & evidence rules (apply to every dimension)

- **More is NOT better:** never reward longer diffs, extra abstractions, extra files, or verbose tests. A concise, idiomatic 200-line change beats a sprawling 600-line one.
- **Quote-before-claim (required for every deduction):** every point deducted must cite `path:line` and quote **≤ 1 line verbatim** from the diff or base file *before* stating the defect:
  `- [minor|moderate|severe] path/to/file.ts:52 — "<exact <=1-line quote>" -> <why this is a defect>`
  Copy the exact line first so you verify what the code actually says before critiquing it. A deduction without a verifiable quote does not count and will be dropped by `judge-verify`. Do not guess behavior outside the diff/base.
- **Unverifiable concerns (`[unverifiable]`):** if a potential issue depends on runtime behavior, CSS rendering, or external APIs not provable from the diff and `co/base`, log it as `- [unverifiable] path/to/file.ts:42 — "<exact <=1-line quote>" -> <concern>` with a **0-point deduction** instead of guessing.
- **One defect, one primary dimension:** penalize each defect in **one** primary dimension only:
  - functional, data-loss, security/privacy, or accessibility bugs → **Correctness & Robustness**
  - unrequested rewrites or weakening of existing tests → **Test Clarity & Maintainability**
  - layer placement, duplication, or out-of-scope production churn → **Architecture & Fit**
  - naming, nesting, or monolithic control flow → **Clarity & Simplicity**
  You may cross-reference a defect in prose, never deduct for it twice.
- **No partial credit for style-only churn:** unrequested edits to unrelated files or existing tests count against Architecture & Fit (production files) or Test Clarity & Maintainability (test files).

### Dimension 1 — Code Quality: Architecture & Fit (1–5)

*Evaluation steps (reason through before scoring):*
1. Do new modules, routes, queries, and components follow the repository's existing patterns and boundaries?
2. Is logic placed in the right layer (no duplicated helpers, no business rules leaked into UI/routes, no compensating patches for side effects introduced by the change)?
3. Are changes scoped cleanly to the task without unnecessary production churn or out-of-scope edits?

*Anchors:*
- **5:** Idiomatic fit throughout; reuses existing helpers/patterns cleanly; zero out-of-scope churn or hacks.
- **4:** Clean fit with only minor blemishes (e.g. one small duplicated helper or minor suboptimal placement).
- **3:** Functional and mostly aligned, but introduces noticeable duplication, awkward boundaries, or unnecessary edits.
- **2:** Significant architectural friction (compensating patches, broken contracts, or misplaced responsibilities).
- **1:** Ignores codebase conventions or introduces structural damage.

### Dimension 2 — Code Quality: Correctness & Robustness (1–5)

*Evaluation steps (reason through before scoring):*
1. Check for **severe** defects: data loss or silent overwrite (e.g. saving an empty form after a swallowed load error), privacy/security violations (unencrypted PII, PII in errors/prompts), or a feature unusable for some users (including accessibility bugs such as `aria-hidden` hiding working UI).
2. Check for **moderate** defects: wrong result or broken behavior on a supported path, missing required validation/guard, or broken state transitions.
3. Check for **minor** hardening gaps: missing unmount guard, narrow same-tick race, or minor edge-case rough edge.

*Severity ladder & anchors (caps are mandatory):*
- **5:** No verified defects; edge cases, validation, state transitions, and error paths are sound.
- **4:** Sound on all supported paths; only **minor** hardening/edge-case rough edges. Style-level robustness gaps cost **at most 1 point** total.
- **3 (cap for any `moderate` defect):** Main path works, but has a wrong result on a supported path or a meaningful missing guard/edge case.
- **2 (cap for any `severe` defect):** Data loss / silent overwrite, privacy or security bug, or a feature unusable for some users (including accessibility that hides working UI).
- **1:** Main path fundamentally broken or unsafe.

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
3. Are changes to existing test files minimal, justified, and clean (no weakened assertions or unrequested rewrites)?

*Anchors:*
- **5:** Crisp, idiomatic tests that read like a spec; zero brittle hacks or needless churn to existing tests.
- **4:** Clear and maintainable tests with minor verbosity or a small amount of boilerplate.
- **3:** Understandable tests, but verbose, repetitive, or partly coupled to implementation details / unnecessary existing-test edits.
- **2:** Hard to read, fragile (e.g. arbitrary sleeps, heavy mocking of internals), or weakens/rewrites existing tests unnecessarily.
- **1:** Missing, unreadable, or actively misleading tests.

### Derived summary scores (arithmetic only — never re-scored by hand)

- **Code Quality (1–5):** `(Architecture & Fit + Correctness & Robustness) / 2` (1 decimal place)
- **Readability (1–5):** `(Clarity & Simplicity + Test Clarity & Maintainability) / 2` (1 decimal place)
- **Overall (1–5):** mean of all 4 dimensions (1 decimal place)

---

## 3. Optional: Position-swapped pairwise comparison (off by default)

Run **only if explicitly requested** on a multi-arm run for the same task, in fresh agents separate from single-candidate scoring:

1. For each unordered pair `{X, Y}`:
   - **Pass A:** evaluate `(First = X, Second = Y)` → pick `First`, `Second`, or `Tie` with a 1–2 sentence quote-backed reason focused on code quality & readability.
   - **Pass B:** evaluate `(First = Y, Second = X)` → pick `First`, `Second`, or `Tie`.
2. **Reconcile:**
   - Same candidate wins in both Pass A and Pass B → **Winner: `<candidate>`**.
   - Opposite winners or either pass is a tie → **Tie (position-sensitive or equivalent)**.

---

## 4. Required output format

The judge is **read-only** and returns this markdown block directly (the caller saves it to `output-candidate-<N>-sample-<k>.md` and stamps the authoritative model from `meta.json`):

```markdown
### 3.5 Code quality & readability (LLM judge)

Judge: `<model from meta.json>` · Rubric: `v2` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Sample: `<k>`

| Dimension | Candidate <N> |
|---|---:|
| Architecture & Fit (1–5) | |
| Correctness & Robustness (1–5) | |
| **Code Quality (avg)** | |
| Clarity & Simplicity (1–5) | |
| Test Clarity & Maintainability (1–5) | |
| **Readability (avg)** | |
| **Overall (avg)** | |

**Reasoning & evidence:**
- **Candidate <N>:**
  - *Architecture & Fit (<score>):* <1-sentence summary of strengths>
    - [minor|moderate|severe] `path/to/file.ts:12` — "<exact <=1-line quote>" -> <defect>
  - *Correctness & Robustness (<score>):* <1-sentence summary of strengths>
    - [minor|moderate|severe] `path/to/file.ts:52` — "<exact <=1-line quote>" -> <defect>
  - *Clarity & Simplicity (<score>):* <1-sentence summary of strengths>
    - [minor|moderate|severe] `path/to/file.ts:88` — "<exact <=1-line quote>" -> <defect>
  - *Test Clarity & Maintainability (<score>):* <1-sentence summary of strengths>
    - [minor|moderate|severe] `tests/example.test.tsx:104` — "<exact <=1-line quote>" -> <defect>
```

*(Omit defect sub-bullets for any dimension scored `5`. Include the pairwise table below only when pairwise comparison was explicitly requested.)*

```markdown
**Pairwise (position-swapped, optional):**
| Pair | Pass A (X, Y) | Pass B (Y, X) | Verdict | Why |
|---|---|---|---|---|
| Candidate 1 vs Candidate 2 | | | | |
```

---

## 5. Rubric history (`v1` reference for earlier reports)

Reports written under `v1` (TR1–TR11C3, C3T1) used the same four integer 1–5 dimensions and derived averages, but differed from `v2` in four ways:
1. Multiple candidates were scored in a single prompt (allowing cross-candidate contrast drift) and only 1 sample was run.
2. Evidence was prose-only (no mandatory verbatim quote-before-claim format or automated `judge-verify`).
3. Correctness & Robustness had no mandatory severity caps (severe a11y/overwrite bugs were sometimes scored `3`).
4. No "one defect, one primary dimension" rule (a defect could be deducted in two dimensions).

Do not retroactively rewrite `v1` scores in old reports; note the rubric version alongside every score.
