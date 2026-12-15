# Handoff: Retroactive LLM-as-a-Judge scoring (Test Runs 1–7)

Your job is to retroactively add **Code Quality & Readability** LLM-as-a-Judge scores to all 7 existing test runs (`CASE_1_TEST_1.md`–`CASE_2_TEST_1.md`) and both overview tables (`test-case-1/overview.md`, `test-case-2/overview.md`), using the exact standard now defined in:

- Rubric & format: `workflow-runtime/skills/test-run/references/llm-judge.md` (`v1`)
- Judge agent: `workflow-runtime/agents/code-quality-judge.md`
- Report format: `workflow-runtime/skills/test-run/references/report-format.md` (`§3.5`, `§1`, `§8`)

Work from `/home/castlemill/repositories/shinobu`. Leave all edits **uncommitted** for the user to review.

---

## Core rules

1. **One dedicated judge agent, one fixed model.** Spawn `code-quality-judge` (`workflow-runtime/agents/code-quality-judge.md`) to do **all** judging across TR1–TR7 using the **same model** (recommended: `claude-opus-5-5` or `gemini-4-neon`, at medium+ effort). Do **not** mix judge models across runs, and do **not** judge the diffs yourself in the orchestrator session (the orchestrator prepares and anonymizes bundles; the judge agent scores).
2. **Strict blinding & separation of tasks.** The judge must receive **only**:
   - the task text / settled spec for that test case, and
   - the anonymized diff bundle(s) (`Candidate 1`, `Candidate 2`, … in randomized order).
   Never pass arm names (`Direct`, `A`, `B`, `Shinobu`, `Reference`), existing `TEST_RUN_*.md` prose, transcripts, cost/time numbers, `current-task/`, `log.md`, or probe/break results to the judge.
3. **Read-only on run code.** Extract diffs into a scratch folder (e.g. `~/repositories/shinobu-test-runs/retro-judge/`) using `git diff` / `git show` / reading backups. Never modify any run's clone, branch, or worktree.
4. **Never open `docs/facturas/`** in any jung checkout.
5. **Do not rewrite existing report findings.** Only **add** `§3.5 Code quality & readability (LLM judge)`, the LLM-judge rows in `§1` and `overview.md`, and the judge note in `§8` (recording the judge model, rubric `v1`, and the date of retroactive scoring).

---

## Step 1. Extract and anonymize every candidate diff

Create a scratch directory `R=~/repositories/shinobu-test-runs/retro-judge/` and save one clean diff bundle per candidate (tracked diff + new untracked source/test files, excluding `current-task/`, `docs/archive/`, `node_modules/`, lockfiles). Mask arm-identifying names in file paths/headers (e.g. `analysis-queue-tr3a` → `analysis-queue-candidate`, `fiscal-profile-tr7b` → `fiscal-profile-candidate`). Keep the `Candidate N → real arm` mapping in `$R/mapping.json` (orchestrator-only).

### Group A — Test Run 1 (jung 2.13 `patient-list-sort`)
- **Task text:** quote from `shinobu_test_runs/test-case-1/test_runs/case-1-test-1/CASE_1_TEST_1.md` (task 2.13).
- **TR1 Direct:** `git -C /home/castlemill/repositories/project-jung diff 0937846~1..871fab5` (verify parent of `0937846` against `CASE_1_TEST_1.md` §2).
- **TR1 Shinobu 1.0:** `git -C /home/castlemill/repositories/shinobu/projects/project-jung diff 94e55df..5e71dc2` (verify base commit in `CASE_1_TEST_1.md` §2).

### Group B — Test Runs 2–6 (jung 2.12 `analysis-queue`)
- **Task text:** quote from `shinobu_test_runs/test-case-1/definition.md` §1 (jung `docs/TASKS_02.md:51`).
- **TR2 Shinobu 1.0:** `git -C /home/castlemill/repositories/project-jung diff b3f8449..a61c9ac` (note in `§8` whether judging `a61c9ac` or merged `1d3550c`; prefer `a61c9ac` as the pipeline output, or note both if `CASE_1_TEST_2.md` §2 distinguishes them).
- **TR3 Direct:** `~/repositories/shinobu-test-runs/tr3/backup/direct/2d7ebe7.patch`
- **TR3 A (merged):** `~/repositories/shinobu-test-runs/tr3/backup/a/tracked.patch` + files in `~/repositories/shinobu-test-runs/tr3/backup/a/untracked/`
- **TR3 B (split):** `~/repositories/shinobu-test-runs/tr3/backup/b/tracked.patch` + files in `~/repositories/shinobu-test-runs/tr3/backup/b/untracked/`
- **TR4 B (split):** `~/repositories/shinobu-test-runs/tr4/backup/b.diff` + `b-untracked.tgz` (note in `§8` that this is final state after the 2 fix rounds, matching `CASE_1_TEST_4.md`).
- **TR5 A (merged):** `~/repositories/shinobu-test-runs/tr5/backup/a/code.diff` + `untracked.tgz`
- **TR5 B (split):** `~/repositories/shinobu-test-runs/tr5/backup/b/code.diff` + `untracked.tgz`
- **TR6 B (split):** `~/repositories/shinobu-test-runs/tr6/backup/b/code.diff` + `untracked.tgz`

### Group C — Test Run 7 (jung 5.2 `fiscal-profile-and-recipient-fields`)
- **Task text:** `~/repositories/shinobu-test-runs/tr7/5.2-spec.md`
- **TR7 Direct:** `~/repositories/shinobu-test-runs/tr7/backup/direct/code.diff` + `untracked.tgz`
- **TR7 A (merged):** `~/repositories/shinobu-test-runs/tr7/backup/a/code.diff` + `untracked.tgz`
- **TR7 B (split):** `~/repositories/shinobu-test-runs/tr7/backup/b/code.diff` + `untracked.tgz`
- **TR7 Reference (`20d37a6`):** `git -C /home/castlemill/repositories/project-jung diff 0e3d8a2..20d37a6 -- ':!docs/future-tasks/*' ':!.gitignore'` (exclude non-brief extras noted in `evaluator.md` §0 so the judge doesn't penalize or reward them).

---

## Step 2. Run the judge agent

Invoke **one** `code-quality-judge` session (or one per task group A / B / C with the **exact same model** to keep context clean and avoid context overload, which Confident AI flags as degrading multi-item accuracy). Passing one group per fresh judge call is preferred so every candidate gets full attention without context fatigue.

For each candidate:
- Obtain the **1–5 referenceless G-Eval scores** (Architecture & Fit, Correctness & Robustness → **Code Quality**; Clarity & Simplicity, Test Clarity & Maintainability → **Readability**; **Overall**) plus file/line evidence.
- **Skip position-swapped pairwise comparison** unless the user explicitly asks to include it.

Save the raw judge outputs under `$R/outputs/` for reproducibility.

---

## Step 3. Update reports and overviews

De-anonymize the candidate labels using `$R/mapping.json` and update:

1. **Each report (`CASE_1_TEST_1.md` through `CASE_2_TEST_1.md`):**
   - Add `### 3.5 Code quality & readability (LLM judge)` using the exact table/format in `llm-judge.md` §4 (note "Scored retroactively on `<date>`").
   - Add the headline rows to `## 1. Summary`:
     - `LLM judge — Code Quality (1–5)`
     - `LLM judge — Readability (1–5)`
     - `LLM judge — Overall (1–5)`
   - Add one bullet in `## 8. Method and sources` (or `## 6. Method and limits` in `CASE_1_TEST_6.md`) noting the judge model, rubric `v1`, retroactive date, and that diffs were anonymized and scored blind.
2. **Both overview tables:**
   - `shinobu_test_runs/test-case-1/overview.md` (add `LLM judge: Code Quality / Readability / Overall (1–5)` rows to §1, §2, §5, §6).
   - `shinobu_test_runs/test-case-2/overview.md` (add the same rows to §1).

---

## Step 4. Reply to the user

Present:
1. Judge model used and confirmation that all 7 runs were scored blind under rubric `v1`.
2. One compact summary table across TR1–TR7 showing **Code Quality**, **Readability**, and **Overall (1–5)**.
3. Any notable patterns (e.g., whether Shinobu B's refactor pass improves readability over Direct/A).
4. List of modified files (all left uncommitted for review).
