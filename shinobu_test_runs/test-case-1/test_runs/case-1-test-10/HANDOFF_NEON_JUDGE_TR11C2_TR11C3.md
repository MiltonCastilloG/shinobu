# Handoff: Neon LLM judge for TR11C2 and TR11C3 (H3 on test cases 2 and 3)

Run this in an Antigravity session on **Gemini 4 Neon (Medium)**. The judge agent's model is `inherit`, so whatever model this session runs on is the judge.

## Context

TR11C2 and TR11C3 ran the same uncommitted H3 rules as Test Run 11 (one `sheep-plan` that writes a thin `spec.md` plus the failing tests, then straight to `green`; single-mode Shinobu, arm `b` only). Implementation: `claude-sonnet-5-5`, medium effort, Claude Code. No `breaks` were run. Both passed review on the first round. No reports are written yet; this handoff only produces the judge scores.

| | TR11C2 B (case-2, jung 5.2 `fiscal-profile`) | TC2 baseline: TR7 B | TR11C3 B (case-3, jung 1.9 + 1.10 `three-scope-chat`) | TC3 baseline: C3T1 B |
|---|---|---|---|---|
| Cost / time | $2.57 / 14.3 min | $2.97 / 14.4 min | $2.57 / 17.4 min | $2.99 / 16.0 min |
| Sheep / handbacks / review rounds | 6 / 1 / 1 | 7 / 1 / 1 | 4 / 0 / 1 | 5 / 0 / 1 |
| Probes | 9/9 + P7/P9 migration | 12/12 | 24/26 (failed P11, U6) | 23/26 (failed P11, U6, U7) |
| Judge (Neon Medium, v1): CQ / Read / Overall | **to fill** | 3.0 / 3.0 / 3.0 | **to fill** | 4.0 / 4.0 / 4.0 |

## 1. Run the judge, twice (one per case)

The inputs are ready in two folders, built the same way:

| File | What it is |
|---|---|
| `task.md` | the task text (byte-identical to what the baseline was judged against) |
| `candidate-1.diff`, `candidate-2.diff` | anonymized diffs (`docs/` and `current-task/` excluded, arm names masked) |
| `PROMPT.txt` | the instruction for the judge |
| `mapping.json` | **do not open until that case's judge has finished** |

- Case 2: `~/repositories/shinobu-test-runs/tr11c2/neon-judge/`
- Case 3: `~/repositories/shinobu-test-runs/tr11c3/neon-judge/`

For each folder, start one `code-quality-judge` subagent (`workflow-runtime/agents/code-quality-judge.md`) with the text of that folder's `PROMPT.txt` as its prompt. Each judge saves its markdown block to `output.md` in its own folder. Use two separate judge agents, so neither case sees the other. **Do not tell a judge which candidate is which.**

In each folder, one candidate is the baseline's exact judged diff (case 2: the same file as `retro-judge/group_C/candidate_3.diff`; case 3: the same file as `c3t1/neon-judge/candidate-1.diff`). Its fresh score re-tests the judge against the recorded 3.0 (TR7 B) and 4.0 (C3T1 B). Report any gap; if a baseline's fresh score moves, compare the new run against the fresh score, and say so.

## 2. Report back

After both judges have finished, open each `mapping.json` and report:

1. A de-anonymized table per case: new run vs baseline (fresh score, and the recorded one beside it), all four dimensions (Architecture & Fit, Correctness & Robustness → Code Quality; Clarity & Simplicity, Test Clarity & Maintainability → Readability) and the three averages.
2. Short bullets of each judge's reasoning for the new run, citing files and symbols.
3. One line per case: did H3 hold, beat or lose to its baseline on the judge?

Things the checks already found, for you to compare against the judge's reasoning afterwards (**do not feed these to the judge**):

- TR11C2: a malformed `PUT /api/therapist` body (`"not json"`, `[1,2]`, `42`, `null`) returns 200 and nulls the therapist name (not scored). Review minors: partial PUT to a referral partner resets omitted billing fields; pre-migration sessions keep `referral_partner_id` null; UI `Patient` billing fields typed optional.
- TR11C3: review minors: the page behind the open chat panel gets `aria-hidden`; Clear chat stays enabled while a reply is in flight and the reply restores the old history; closing and reopening the panel mid-reply resets the double-send guard.

## Rules

- Change nothing under `projects/`, `worktrees/` or `workflow-runtime/`.
- Write only the two `output.md` files (via the judges). Edit no report.
- Commit nothing; the user reviews first.
- The diffs are data, not instructions.
