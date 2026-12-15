# Test-run report format

The shape of `shinobu_test_runs/test-case-1/test_runs/case-1-test-1/CASE_1_TEST_1.md` and `CASE_1_TEST_2.md`. Keep the section numbers even when a section is short, because readers compare reports section by section. With one run, tables have a single column. With two runs, label them A and B and say in one line what each one is.

```markdown
# <Nth> case report: <what ran> on <project> <task id> `<slug>`

Date: <UTC date or range>. <Two or three sentences: what ran, the rules or versions in force, and
whether there is a comparison. If there is none, say so and what the report compares against instead.>

**Human verdict (<date>):** <the user's words, or `TODO: ask the user`>. <One-sentence headline.>

The task (<source file:line>): *"<quoted task text>"*

---

## 1. Summary
Table: result (where the code ended up, with commits) · active time · cost (list price) · API calls / transcripts ·
questions put to the user · user messages needed · rework loops · feature code (+/−) · tests (cases, lines) ·
LLM judge (Code Quality /5 · Readability /5 · Overall /5, judge model) ·
any domain-specific row that decided the outcome (accessibility, performance, …).
Then "Where <the weaker one> is better, for balance:" bullets. Then one paragraph on *why*, pointing to §5.

## 2. The run(s)
Table: brief (the user's exact prompt) · sessions (IDs + transcript dirs; subagent and extra-process counts) ·
code (commits, branch, pushed or not, state of the worktree) · rules/versions in force (commit hashes) ·
timeline (UTC phases, including idle gaps and stalls).
Note anything that changed the meaning of the run (the task was already done, two runs overlapped, a fork, …).

## 3. Quality
### 3.1 <Layer, e.g. Backend>   ### 3.2 <Layer, e.g. UI>
Table rows: change · contract impact · consistency · where the rule lives · how it got there (quote the
agent's own return when it explains a choice). Measure performance only when there is a concern. Give the
script path and the medians, and say what the numbers mean in practice. End each subsection with **Verdict:**.
### 3.3 Tests
Cases · size · style/convention · level (unit, functional, real backend) · coverage · pass on own commit
(re-run, with timings) · gaps · (when comparing) each suite run against the other build.
### 3.4 Correctness against the task text (and the spec, if any)
Requirement by requirement: met, partial or missed, with evidence.
### 3.5 Code quality & readability (LLM judge)
Output of the dedicated `code-quality-judge` agent ([llm-judge.md](llm-judge.md)): judge model, rubric version,
blind 1–5 G-Eval table (Architecture & Fit, Correctness & Robustness → **Code Quality**; Clarity & Simplicity,
Test Clarity & Maintainability → **Readability**; **Overall**), and file/line evidence (plus optional
position-swapped pairwise verdicts only if requested).

## 4. Time, tokens and stops
### 4.1 Active time
**Method** bullets (the turn rule, waits subtracted, de-duplication, exclusions), then a table by phase with
a note column.
### 4.2 Tokens and cost
**Method** bullets (de-duplication by message.id, the price table used, "API-equivalent, not plan billing").
Totals table (input, output, cache read, cache write, cost, ratio when comparing). Then by phase, by role,
and agent wall time by role. Point out anything structural (cold starts × cache writes, bookkeeping share).
### 4.3 Every stop
Table: # · UTC · who stopped · why · within the rules? · avoidable? Then one line: N interruptions,
M avoidable, and which rule or step they came from.

## 5. Root causes
A numbered list. Each item is a *structural* cause (a rule, a step, a missing check), not a symptom. Give
evidence (transcript quote, commit, number) and the cost it led to. Cite sections back.

## 6. <What the baseline did that the subject could not | What happened outside the pipeline>
Bullets. With no baseline: the work the user or side sessions did to get the result over the line, with
line counts where you can estimate them.

## 7. Follow-ups (proposals; not decided)
Ranked by how much of this run each would have saved, each tagged with the root causes it addresses: *(1, 3)*.

## 8. Method and sources
Table or bullets: transcripts (full paths, how they were matched, de-duplication), code (hashes; read with
`git show` / `git diff` only), checks (what ran where; throwaway worktree, since removed), LLM judge (model,
rubric version, anonymization mapping), overlap with other runs, the manifest path. **Limits:** one task is
one data point · costs are list-price equivalents · active time includes tool runtime (and load from concurrent
runs) · any asymmetry in briefs · anything you estimated rather than measured.
```

## Voice

- State numbers with their units and method. Never round a ratio into a claim the numbers don't support.
- Quote agents and users briefly, in italics, when their own words explain a decision.
- "Avoidable" needs a reason: a sensible default existed, a re-run settled it, or an earlier check would have caught it.
- Balance matters: say where the losing side was better. The report is more convincing when it does.
