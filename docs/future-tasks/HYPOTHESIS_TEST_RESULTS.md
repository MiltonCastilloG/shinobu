# Shinobu Hypothesis Test Results

Date: 2026-12-16  
Companion to: [`SHINOBU_HYPOTHESIS.md`](SHINOBU_HYPOTHESIS.md) · Audit & protocol: [`../../shinobu_test_runs/docs/TEST_RUN_GAPS.md`](../../shinobu_test_runs/docs/TEST_RUN_GAPS.md)

**Cost & quality bar (settled 2026-12-16):**
- **Cost:** Pipeline overhead alone ≤ 1.0× Direct ⇒ **total Shinobu cost ≤ ~2.0× Direct** (less is better; >2.0× is acceptable when quality is ensured).
- **Quality:** Match or beat Direct across the **full workflow** (including `refactor` and `review`), measured with v1+v2 probes, `breaks`, and **v2 LLM judge** (`Gemini 4 Neon (Medium)`, 3 samples + anchor, `judge-verify`).
- **Frozen v2 baselines (`judge-cal/`):** TR7 B **3.9** (Case 2) · TR10 B **4.4** (Case 1) · C3T1 B **4.3** (Case 3).

---

## Hypothesis Status

| Hypothesis | Status | Verdict |
|---|---|---|
| **H1** — Structural Contract Before Tests | Open (weakened on Case 1) | Not formally tested; partly addressed by `## Constraints` in `469fbcc`. |
| **H2** — Executable Tests as Source of Truth | Partially probed via H3 | Executable tests replace `## Scenarios` / `Tests to update`; keeping minimal `spec.md` (`Overview` + `Constraints`) instead of deleting it. |
| **H3** — Stage Recombination (`plan` + `red`) | **Tested (TR11, TR11C2, TR11C3)** | **Split: merge VALIDATED on cost (−13% to −14%); thin spec without Design REFUTED.** Kept merge + added `## Constraints` in `469fbcc`; needs clean re-test. |
| **H4** — Vertical-Slice Chunking (Scale) | Not yet tested | Case 3 single-shot B passed cleanly in 1 round (`c3t1`, `tr11c3`); H4 stays deferred unless scale regressions appear. |

---

## H3 Experiment — Merged `plan` + `red` & Thin `spec.md`

### Setup & Confounds
- **Runs:** `tr11` (Case 1, `jung 2.12`), `tr11c2` (Case 2, `jung 5.2`), `tr11c3` (Case 3, `jung 1.9+1.10`) on 2026-12-14.
- **Model & tool:** `claude-sonnet-5-5` (medium effort, bypass permissions) in Claude Code; uncommitted H3 rules on top of `f1bc2d1` (Mode A / `sheep-build` removed).
- **Confounds recorded:**
  1. **Stale prompts on Cases 2 & 3:** `tr11c2` and `tr11c3` ran before `case.json` was updated (22:12 UTC), so their prompts still told `plan` to copy the full spec word for word. **Only `tr11` tested the thin spec; `tr11c2` and `tr11c3` tested the `plan+red` merge only.**
  2. **Parallel execution:** `tr11c2` and `tr11c3` overlapped (21:34–21:48 UTC), inflating active time (`test:all` 45–61s vs 28s solo; Case 3 `green` 5.8 min vs 4.3 min at lower cost) and causing 1 timeout flake. Transcript check confirmed **0 cache TTL evictions** (tokens/cost were unaffected).
  3. **Missing checks & `rules.txt` gap:** `breaks` was skipped in `tr11c2`/`tr11c3`; `rules.txt` omitted untracked `workflow-runtime/rules/build-rules.md`; all arms are $n = 1$.

### Results vs. Baselines & Direct

| Metric | Case 1: **TR11 B (H3)** vs TR10 B (Direct TR3) | Case 2: **TR11C2 B (H3)** vs TR7 B (Direct TR7) | Case 3: **TR11C3 B (H3)** vs C3T1 B (Direct n/a¹) |
|---|---|---|---|
| **Whole-run cost** | **$3.25** vs $2.55 (+$0.70, +27%) · Direct $0.95 | **$2.57** vs $2.97 (**−$0.40, −13%**) · Direct $1.20 | **$2.57** vs $2.99 (**−$0.42, −14%**) · Direct n/a¹ |
| **Total vs Direct bar (~2.0×)** | 3.42× (TR10: 2.68×) | **2.14×** (TR7 B: 2.48×) | n/a¹ |
| **`plan` + `red` sheep cost** *(excl. parent)* | **$2.20** vs $1.71 (+$0.49; incl. $0.63 prototype) | **$0.88** vs $1.11 (**−$0.23**; +$0.12 handback red) | **$1.18** vs $1.46 (**−$0.28**) |
| **Active time (min)** | 15.6 vs 13.7 (+1.9) | 14.3 vs 14.4 (−0.1, *parallel*) | 17.4 vs 16.0 (+1.4, *parallel*) |
| **Sheep / API calls / handbacks** | 4 / 96 / 0 (TR10: 5 / 103 / 0) | 6 / 100 / 1 ($0.20) (TR7: 7 / 119 / 1, $0.28) | 4 / 81 / 0 (C3T1: 5 / 97 / 0) |
| **Review rounds (fixes triggered)** | 1 (`pass`, 0 fixes) | 1 (`pass`, 0 fixes) | 1 (`pass`, 0 fixes) |
| **`test:all` ×2 · `check` · `typecheck`** | green ×2 · 1 old warn · clean | green ×2 · 1 old warn · clean | green ×2 · 1 old warn · clean |
| **Probes v1** | **9/18** vs 11/18 (−2: P5, P7; renamed fn) | **9/9** + P7/P9 vs 12/12 (same set) | **24/26** vs 23/26 (+1: U7; failed P11, U6) |
| **Probes v2 (open-spec defects)** | – | **0/3** (failed V1 bad-body, V2 phone, V3 load err) | **0/2** (failed V1 `aria-hidden`, V2 Clear race) |
| **Deliberate breaks** | **12/15** vs 13/15 | *not run* (TR7 B: 14/15) | *not run* (C3T1 B: 18/19) |
| **Judge v1 (CQ / Read / Overall)** | **3.5 / 4.5 / 4.0** vs 4.5 / 4.5 / 4.5 | **3.5 / 4.0 / 3.8** vs 3.5 / 3.5 / 3.5 | **3.0 / 4.0 / 3.5**² vs 4.0 / 4.0 / 4.0 |
| **Judge v2 (`judge-cal/`, Overall)** | *not run* (TR10 B v2: **4.4**) | **3.3** (Corr capped at 2) vs TR7 B v2 **3.9** (**−0.6**) | **4.0** (Corr capped at 2) vs C3T1 B v2 **4.3** (**−0.3**) |

¹ Case 3 Direct (`f3c51a3`) ran on Gemini 4 Neon in Antigravity (unscored under the canonical-model rule); a Claude Code Sonnet 5.5 Direct baseline is queued next.  
² `tr11c3` v1 judge header printed `gemini-3.1-pro` and contained 1 factual error (`results_json`); v2 calibration (`judge-cal/sev-2`) verified 4/4 claims with 0 rejected.

### Cost & Output Anatomy (from raw transcripts)

| Run / Arm | Total | Output $ | Cache Read $ | Cache Write 5m $ | Cache Write 1h $ *(parent)* | `Bash` chars (`test/check` · `read/search` · `git`) |
|---|---:|---:|---:|---:|---:|---|
| `tr7/direct` (C2) | $1.20 | $0.33 (27%) | $0.38 (31%) | $0.00 (0%) | $0.50 (41%) | 151k (11k · 139k · 0k) |
| `tr10/b` (C1 base) | $2.55 | $0.83 (33%) | $0.69 (27%) | $0.87 (34%) | $0.16 (6%) | 420k (109k · 253k · 57k) |
| `tr11/b` (C1 H3) | $3.25 | $0.98 (30%) | $1.09 (33%) | $0.96 (29%) | $0.22 (7%) | 417k |
| `tr11c2/b` (C2 H3) | $2.57 | $0.65 (25%) | $0.74 (29%) | $0.96 (37%) | $0.22 (9%) | 409k (58k · 263k · 87k) |
| `tr11c3/b` (C3 H3) | $2.57 | $0.93 (36%) | $0.65 (25%) | $0.83 (32%) | $0.16 (6%) | 359k (68k · 211k · 79k) |

Key cost observations:
- **Uncached input is $0.00** across all runs; **cache writes are 36%–46%** of total spend ($1.03–$1.40 vs Direct's $0.50).
- **Parent 1h cache tax:** Pasting an 8 KB spec into `sheep-plan`'s prompt in TR11 pushed parent cost from $0.26–$0.31 to **$0.42** ($0.22 in 1h cache writes).
- **Zero-fix `review` across 9 B runs (TR6–TR11C3):** `sheep-review` ($0.12–$0.21/run) passed on round 1 every time, rating real bugs (`tr7` bad body, `tr9`/`tr11` polling `try/catch`, `tr11c3` `aria-hidden` & Clear-chat race) as `[minor]`.
- **`Bash` `test/check` noise:** Passing test/check runs account for **58k–109k chars (14%–25%)** of `Bash` output across 20–27 calls per run (vs Direct's 11k / 8 calls).

---

## Conclusions & Result of H3

1. **H3 Part 1 — Merging `plan` + `red`: VALIDATED.** On Cases 2 and 3, the merge saved **−$0.40 (−13%)** and **−$0.42 (−14%)** total (−$0.23 and −$0.28 sheep-only), cutting 1 spawn and bringing Case 2 to **2.14× Direct**. Case 1's +$0.70 overrun was caused by a one-off unrequested $0.63 scratchpad prototype in `sheep-plan` that did not repeat.
2. **H3 Part 2 — Thin `spec.md` without Design: REFUTED.** Dropping the settled Design on Case 1 caused `green` to invent `queuePendingSessions()`, drop the `database` param and `try/catch` guard, and lose 2 probes (P5, P7) and −1.0 Code Quality.
3. **Quality regressions on Cases 2 & 3 were orthogonal to the merge:** `tr11c2`'s 0/3 v2 probes (v2 judge 3.3 vs 3.9) and `tr11c3`'s 0/2 v2 probes (`green` layering variance + `review` passing `aria-hidden` and Clear-chat race as `[minor]`) came from open-spec gaps, `green` variance, and lenient `review` severity — not from merging `plan` and `red`.

---

## Decisions Made (committed in `469fbcc` + 2026-12-16 review)

| # | Decision | Status |
|---|---|---|
| **1** | **Keep the `plan+red` merge** and retire Mode A (`sheep-build`). | Committed (`469fbcc`). |
| **2** | **Keep minimal `spec.md` (`## Overview` + `## Constraints`), do NOT delete `spec.md`.** Preserves fixed names/boundaries for `green`, keeps `review` blind until step 4 (`review-execution/SKILL.md:14`), and avoids parent 1h-cache bloat. | Committed (`469fbcc`). |
| **3** | **Keep `refactor` and `review` in the full workflow; tighten `review` severity.** Data loss, silent overwrite, privacy, and `aria-hidden` on visible UI are now `[major]`/`[blocking]` (`review-execution/SKILL.md:32`). | Committed (`469fbcc`), awaiting test run. |
| **4** | **Decouple `S1:` scenarios from `it()` and upgrade `red-refactor`.** Cap `it()` size (~50–60 lines), forbid mid-`it()` resets. | Committed (`469fbcc`), awaiting test run. |
| **5** | **Do not add a scratchpad-prototype ban yet.** Treat TR11's $0.63 prototype as a one-off unless it recurs. | Decided (2026-12-16). |
| **6** | **Adopt runner-agnostic quiet-on-pass `test/check` output + `measure.py` anatomy.** Cuts 58k–109k chars of passing test stdout in both 2.x and 3.0 without touching `shinobu-workspace.yaml`. | Handoff ready (`shinobu_test_runs/HANDOFF_QUIET_TEST_OUTPUT.md`). |
| **7** | **Adopt tiered evaluation protocol & frozen v2 baselines.** ~$3–$4 reject (Tier 1 serial + v1/v2 probes + `breaks`), ~$7–$10 keep (Tier 2 + gated v2 judge, $n=2$ only on borderline); run 1 canonical Case 3 Direct arm (~$1.50). | Decided (2026-12-16); see `TEST_RUN_GAPS.md` §5–§6. |

**Next step:** Run the one-time Case 3 Claude Code Direct baseline (~$1.50), then run a clean Tier 1 check of `469fbcc` (with the updated `case.json` prompts, v1+v2 probes, `breaks`, and v2 judge) to verify `## Constraints` and the upgraded `review` severity.
