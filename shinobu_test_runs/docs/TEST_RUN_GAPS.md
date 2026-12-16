# What our test runs can't tell us yet (and where the money goes)

Date: 2026-12-16. Analysis of the existing Shinobu test-run harness (`harness/harness.py`), measurement script (`workflow-runtime/skills/test-run/scripts/measure.py`), case evaluators (`test-case-{1,2,3}/`), recent reports (TR7, TR9, TR10, C3T1, TR11, TR11C2, TR11C3), and raw transcripts in `~/repositories/shinobu-test-runs/`. No new implementation runs or LLM judge calls were made.

**Bar under test (user's Pipeline Cost Bar, clarified 2026-12-16):** The **pipeline overhead alone** (total − Direct) should ideally be ≤ 1.0× Direct — i.e., **total Shinobu cost ≤ ~2.0× Direct** (less if possible; even >2.0× is acceptable when quality is ensured), while matching or exceeding Direct's quality across the full workflow (including `refactor` and `review`). Under this bar, the first wave of test runs has already brought Shinobu close: Case 2 dropped from $2.97 (2.48× Direct's $1.20) in TR7 B to **$2.57 (2.14×)** in TR11C2 B, and Case 1 dropped from $17.43 (TR2) / $3.97 (TR3) to **$2.55 (2.68× Direct's $0.95)** in TR10 B.

**Headline:**
1. **Decision strength:** Three of the last five test-run verdicts (**TR10**, **TR11C2**, **TR11C3**) do not survive scrutiny, and **TR11**'s cost conclusion is confounded by a one-off $0.63 prototype. Every verdict rests on $n = 1$ stochastic run, Case 3 has never had a scored Claude Code Direct arm, and the new v2 LLM judge calibration (`judge-cal/`) flips **TR11C2** from a +0.3 quality win to a **−0.6 loss** (3.3 vs TR7 B's 3.9).
2. **Where Shinobu wastes money:** Uncached input tokens are ~0% ($0.00) of every run. **Cache writes are the #1 token-type cost (36%–46%, $1.03–$1.40 on Shinobu B vs $0.50 on Direct)** because every sheep starts cold and ingests 432k–521k chars of `Bash` + `Read` tool output (3.4× Direct's 155k chars). By role, **test-writing (`plan` + `red`) takes 39%–68% of total spend ($0.88–$2.20)**, while **pure overhead (`parent` + `refactor` + `review`) consumes 22%–33% ($0.52–$0.85)** — with `sheep-review` triggering **0 rework loops across the last 9 consecutive B runs** (100% round-1 `review: pass`) even when it spotted real defects.
3. **Evaluation cost:** A full multi-case rule decision currently costs **~$12–$16** and **~1.5–2.5 hours** (3 implementation arms $7.50–$9.50 + Opus orchestrator $2–$4 + v2 judge 6×3 calls ~$1.20–$2.00). Tiered gating (Tier 0 replay → Tier 1 single-case canary + free deterministic checks → Tier 2 multi-case + v2 judge only on survivors) cuts the cost of rejecting a bad rule to **~$1.50–$3.50 (20–30 min)** and a full keep decision to **~$7–$10 (55–75 min)** with stronger evidence.

---

## 1. Decisions the runs are used for

Test runs support five distinct decisions. Each requires a different level of evidence; treating all five with the same ad-hoc single-run report is why verdicts have been fragile.

| Decision | Question answered | Minimum evidence required | Current status |
|---|---|---|---|
| **1. Keep or revert a rule change** | Did this specific rule change improve cost, time, or quality without regressions? | Single-variable isolation (exact `rules.txt` + recorded prompt), deterministic checks (`test:all` ×2, `check`, `typecheck`, v1+v2 probes, `breaks`), effect size larger than run-to-run noise (or $n \ge 2$ when the delta is <20% cost or ≤0.5 judge), and verified judge scores with anchor. | **Weak.** $n=1$ per arm; TR10 changed two rules at once; TR11C2/C3 ran with stale prompts; `breaks` skipped in TR11C2/C3; `rules.txt` omits untracked files. |
| **2. Cost bar against Direct** | Does Shinobu's pipeline overhead stay ≤ 1.0× Direct (total ≤ ~2.0× Direct) on the same model, tool, and task? | Like-for-like Sonnet 5.5 Claude Code Direct baseline on each case, same accounting boundaries (whole-run vs whole-run, parent separated), refreshed when Claude Code or model pricing/routing changes, with variance bounds. | **Broken on Case 3; stale on Cases 1–2.** Case 3 has no Claude Code Direct arm (only an unscored Antigravity Gemini baseline). Case 1 Direct ($0.95) is from TR3; Case 2 Direct ($1.20) is from TR7 ($n=1$ each). |
| **3. Quality bar against Direct** | Does Shinobu match or beat Direct on correctness, test strength, and code quality? | Same-case Direct comparison on: v1+v2 probes, `breaks` caught (with `NOT RUN` resolved), verified v2 LLM judge (3 samples + anchor, mean & range), and human review of open `[minor]` findings. | **Partially blind.** v1 probes missed 5 user-hurting defects in TR11C2/C3 (v2 probes now catch those 5, but only retroactively). Direct's break score is strong on Case 2 (14/15) and weak on Case 3 (9/18, non-canonical tool). |
| **4. Baseline selection** | Which case or arm is the reference point for future runs? | Immutable recorded inputs (`run.json` with prompt hash, `rules.txt` including untracked files, `case.json` hash), complete deterministic + judge v2 scores, and an explicit human verdict. | **Drifting.** `tr11c2`/`tr11c3` have `TODO` human verdicts; judge v1→v2 shifted baseline scores (TR7 B: 3.0 → 3.5 → 3.9); `case.json` prompts changed in place without versioning. |
| **5. Where to cut Shinobu's cost next** | Which phase, overhead, token type, or loop has the worst quality-per-dollar? | Per-role token-type dollar split (`output`, `cache_read`, `cache_write_5m`, `cache_write_1h`), tool-output byte/char volume, duplicate file reads, handback frequency, and **phase outcome tracking** (edits made by `refactor`, defects actually fixed by `review`). | **Missing from reports.** `measure.py` outputs totals and per-role tokens, not dollar-by-token-type, cold-vs-growth cache writes, tool-output bloat, or phase effectiveness. |

---

## 2. Cost anatomy from existing runs

All numbers below are computed directly from the backed-up transcripts in `~/repositories/shinobu-test-runs/<run>/backup/<arm>/transcripts/`, deduplicated by `message.id` and priced with `workflow-runtime/skills/test-run/references/prices.json` (Sonnet 5.5 list prices: input $2.00/M, output $10.00/M, cache read $0.10/M, 5m cache write $2.50/M, 1h cache write $4.00/M). Every run total matches its published report to the cent.

### 2.1 Shinobu's cost: token-type and cache anatomy

| Run / Arm | Total | Output $ (%) | Cache Read $ (%) | Cache Write 5m $ (%) | Cache Write 1h $ (%) | Uncached In $ | Tool result chars (`Bash` / `Read`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `tr7/direct` (Case 2) | **$1.20** | $0.33 (27%) | $0.38 (31%) | $0.00 (0%) | $0.50 (41%) | $0.00 | 155k (151k / 4k) |
| `tr7/a` (Case 2, merged) | **$1.73** | $0.45 (26%) | $0.54 (31%) | $0.56 (32%) | $0.18 (10%) | $0.00 | – |
| `tr7/b` (Case 2, split) | **$2.97** | $0.83 (28%) | $0.93 (31%) | $1.03 (35%) | $0.18 (6%) | $0.00 | 521k (376k / 145k) |
| `tr9/b` (Case 1) | **$3.72** | $1.05 (28%) | $1.27 (34%) | $1.18 (32%) | $0.22 (6%) | $0.00 | – |
| `tr10/b` (Case 1) | **$2.55** | $0.83 (33%) | $0.69 (27%) | $0.87 (34%) | $0.16 (6%) | $0.00 | 499k (420k / 79k) |
| `tr11/b` (Case 1, H3) | **$3.25** | $0.98 (30%) | $1.09 (33%) | $0.96 (29%) | $0.22 (7%) | $0.00 | 484k (417k / 67k) |
| `c3t1/a` (Case 3, merged) | **$1.81** | $0.60 (33%) | $0.42 (23%) | $0.60 (33%) | $0.19 (10%) | $0.00 | – |
| `c3t1/b` (Case 3, split) | **$2.99** | $1.04 (35%) | $0.81 (27%) | $0.98 (33%) | $0.16 (5%) | $0.00 | 498k (356k / 142k) |
| `tr11c2/b` (Case 2, H3) | **$2.57** | $0.65 (25%) | $0.74 (29%) | $0.96 (37%) | $0.22 (9%) | $0.00 | 466k (409k / 57k) |
| `tr11c3/b` (Case 3, H3) | **$2.57** | $0.93 (36%) | $0.65 (25%) | $0.83 (32%) | $0.16 (6%) | $0.00 | 432k (359k / 73k) |

**Structural findings from the token split:**
- **Uncached input is zero ($0.00).** All spend splits almost evenly into three buckets: **Cache Writes (36%–46%)**, **Output (25%–36%)**, and **Cache Reads (25%–34%)**.
- **Cache writes are mostly context growth, not just initial cold starts.** In `tr7/b`, total cache writes are $1.21 ($0.31 first-call cold starts across 8 transcripts + **$0.90** subsequent context growth), vs Direct's $0.50 ($0.10 + $0.40). Every sheep re-reads code and re-runs `pnpm test:all` / `git diff` via `Bash`, pumping 432k–521k chars into isolated caches (3.4× Direct's 155k chars).
- **The parent pays the 1-hour cache-write premium ($4.00/M = 1.6× the 5-minute rate).** Every subagent uses 5-minute cache writes (`CW5`), while the parent session uses 1-hour cache writes (`CW1`: $0.16–$0.22 on every Shinobu run, matching `parent`'s entire cache-write cost).

### 2.2 Shinobu's cost by role and quality-per-dollar

| Role | Recent B range ($ / share) | Token profile (typical B run) | Direct equivalent (TR7) | What the dollars actually bought in TR7–TR11C3 |
|---|---:|---|---|---|
| **1. `plan` + `red` (test writing)** | **$0.88–$2.20** (39%–68%) | Heavy output ($0.30–$0.77) + cache write ($0.34–$0.60) + cache read ($0.23–$0.83) | $0.37 (tests) + $0.34 (reading) = **$0.71** | **Highest real value, worst cost multiplier (2.5×–3.3× Direct).** Drives break-catching (C3T1 B 18/19 vs Direct 9/18; TR3 B 12/15 vs Direct 8/15), but wastes money on cold reads, 700–1,028-line monolithic task files, and unrequested prototypes (TR11: $0.63). H3 merge saved $0.23–$0.28 in sheep cost on Cases 2–3. |
| **2. `green` (implementation)** | **$0.31–$0.89** (10%–30%) | Balanced output ($0.09–$0.25) + cache write ($0.15–$0.35) | **$0.42** (feature code) | **Core work + second cold read.** On Case 2, `green` ($0.64–$0.89) costs 1.5×–2.1× Direct's feature-code phase because it re-reads the codebase from cold after `red`/`plan`. |
| **3. `parent` (Shinobu orchestrator)** | **$0.26–$0.43** (10%–17%) | 50%–60% 1h cache write ($0.16–$0.22), minimal output ($0.04–$0.07) | **$0.00** | **Pure orchestration tax.** Buys zero code or test quality. Inflated by 1h cache writes and pasting full specs into prompts (TR11: $0.42 vs TR10: $0.26). |
| **4. `refactor`** | **$0.14–$0.21** (5%–8%) | 55%–60% cache write ($0.08–$0.12), tiny output ($0.02–$0.04) | **$0.00** | **Near-zero marginal quality.** TR7 merged 2 loops; TR10 deleted 2 dead-code items; TR11 made **0 edits**; TR11C3 made 3 small cleanups while missing `routes/` layering and 600 lines of whitespace churn. |
| **5. `review`** | **$0.12–$0.21** (5%–8%) | 55%–65% cache write ($0.08–$0.13), tiny output ($0.03–$0.04) | **$0.00** | **$0.00 of code fixes across 9 consecutive B runs.** Returned `review: pass` on round 1 in TR6, TR7, TR8, TR9, TR10, TR11, C3T1, TR11C2, TR11C3. Caught real bugs (TR7 bad body, TR9/TR11 polling `try/catch`, TR11C3 `aria-hidden` & Clear-chat race) but rated every one `[minor]` and passed. |
| **6. Handbacks (`green→red→green`)** | **$0.00–$0.30** (0%–10%) | Extra cold starts on 2 sheep | **$0.00** | **Avoidable rework.** Triggered in 4 of 7 recent B runs (TR7 $0.28, TR8 $0.24, TR9 $0.30, TR11C2 $0.20) by stale assertions in existing tests (`db.test.ts`, `TherapistProfile.functional`, `App.test.tsx`). |

**Top 4 Shinobu cost drivers (ranked):**
1. **Test-writing bloat & split cold-reads (`plan` + `red`, $0.88–$2.20, 39%–68%):** Costs 2.5×–3.3× Direct's tests alone, and exceeds Direct's *entire* run cost ($1.20 on Case 2; $0.95 on Case 1) before `green` even starts.
2. **Multi-sheep context & cache-write multiplication ($1.03–$1.40 cache writes vs Direct's $0.50):** Splitting one task across 5–7 isolated subagents multiplies tool-result ingestion (432k–521k chars vs 155k) and cache writes by 2.1×–2.8×.
3. **Zero-ROI overhead sheep (`parent` + `refactor` + `review`, $0.52–$0.85, 22%–33%):** Alone equals **45%–70% of Direct's entire budget**, yet `parent` adds no quality, `refactor` rarely changes architecture, and `review` triggered 0 fixes in 9 runs.
4. **Preventable handbacks ($0.20–$0.30 when hit):** Occurs in >50% of runs from un-grepped existing tests.

**What `data/` cannot currently separate (blind spots):**
- **Thinking tokens vs visible code/text tokens:** Claude Code's `output_tokens` lumps extended thinking, prose, and tool-call JSON into one number. We cannot tell whether `red`'s 57k–77k output tokens are mostly test code or thinking loops.
- **File reading vs test output inside `Bash`:** Agents read files via `Bash` (`cat`, `sed`, `rg`, `git diff`) as well as `Read`. `Bash` accounts for 356k–420k chars of tool results per B run, but `measure.py` does not separate noisy `pnpm test:all` stdout from file reads.
- **Orchestrator & evaluation session costs:** The Opus session running the harness and writing reports is never measured.

### 2.3 Evaluation cost per keep/revert decision (today)

| Component | Single-case run (e.g. TR10) | Multi-case sweep (e.g. H3: TR11 + TR11C2 + TR11C3) | Basis / source |
|---|---:|---:|---|
| Implementation arms (Shinobu B, Sonnet 5.5) | $2.55–$3.72 · 14–19 min | **$8.39** · **47.3 min** | TR10 ($2.55), TR11 ($3.25) + TR11C2 ($2.57) + TR11C3 ($2.57) |
| Direct baseline (when run) | $0.95–$1.20 · 4–5 min (often skipped) | $0.00 (skipped in TR9–TR11C3) | TR3 ($0.95), TR7 ($1.20) |
| Deterministic checks (`check` + `breaks`) | $0.00 · ~8–12 min (+regex fixes) | $0.00 · ~15–25 min (`breaks` skipped on C2/C3) | `check` ~2 min/arm; `breaks` ~6–10 min/arm serial |
| LLM judge — old v1 (1 sample + anchor) | ~$0.10 · ~3–5 min | ~$0.30 · ~10–15 min | 1 Antigravity call per case |
| LLM judge — **new v2 (3 samples × [cand + anchor] = 6 calls/arm)** | **~$0.40–$0.70 · ~8–12 min** | **~$1.20–$2.00 · ~25–35 min** | 6 fresh Gemini 4 Neon subagents per arm + `judge-verify` |
| Orchestrator session (Opus, harness + report) | ~$1.00–$1.50 · ~15–25 min | ~$2.50–$4.00 · ~35–50 min | Unmeasured in `data/`; estimated from session length |
| **Total per decision (with v2 judge)** | **~$4.00–$6.00 · ~45–65 min** | **~$12.00–$16.00 · ~2.0–2.5 hours** | Excludes aborted runs (TR3: $4.69 sunk; TR9: 1 aborted B) |

---

## 3. Gap table

Sixteen gaps verified against existing files and run data (1–13 from the handoff, plus 14–16 discovered during this audit). Each fix is marked **free/deterministic** or **paid/LLM**.

| # | Gap | Evidence (file, run, number) | Decision weakened | Severity: could it flip a verdict or hide a major cost cut? | Cheapest fix (**free/deterministic** vs **paid/LLM**) | Net cost & time impact per run |
|---|---|---|---|---|---|---|
| **1** | **One sample per arm ($n = 1$)** | Every run TR3–TR11C3 is $n=1$. `green` variance alone swung CQ by ±0.5–1.0 in TR10 (invented `usePolling.ts`) and TR11C3 (`routes/` + `ChatDock`, −1.0 CQ). TR11's $0.63 prototype did not repeat in TR11C2/C3. | Keep/revert, Cost bar, Quality bar | **Critical — flips verdicts.** Directly drove TR10's keep (green luck credited to `refactor` v2), TR11's cost fail ($0.63 one-off), and TR11C3's −1.0 CQ drop. | **Paid/LLM (gated):** keep $n=1$ for Tier 1 screening; run $n=2$ (or $n=3$) **only** when a candidate passes Tier 1 and its cost delta is <20% or judge delta is ≤0.5. | +$0 on clear rejects; +$2.50–$3.00 (+15 min) only on borderline keep candidates. |
| **2** | **No Direct arm in recent runs (and never on Case 3)** | TR9–TR11C3 had 0 Direct arms. Case 1 Direct = TR3 ($0.95); Case 2 Direct = TR7 ($1.20); Case 3 Direct = Antigravity Gemini (`f3c51a3`, unscored under `running-a-test.md`). | Cost bar vs Direct, Quality bar vs Direct | **High — blinds the core bar.** Case 3 cannot be scored against Direct at all. On Cases 1–2, Claude Code harness/model drift would silently invalidate the 1× target. | **Paid/LLM (periodic):** run 1 canonical Claude Code Sonnet 5.5 Direct arm on Case 3 once (~$1.30–$1.80), then refresh 1 Direct canary per model/harness version bump (not every run). | +$1.50 once for Case 3; ~$0.15 amortized per rule test. |
| **3** | **Probes miss open-spec defects; v2 retrofits don't scale alone** | All 5 user-hurting bugs in TR11C2/C3 (bad body, phone code, silent load error, `aria-hidden`, Clear-chat race) passed v1 probes. New v2 probes catch all 5 (`tr11c2`: 0/3 v2; `tr11c3`: 0/2 v2). | Quality bar, Keep/revert | **High — flipped TR11C2.** TR11C2 looked 100% on v1 probes while shipping 3 real UI/API defects. Reactive v2 probes catch *past* bugs, not novel ones on future cases. | **Free/deterministic:** build a reusable **invariant probe checklist** (malformed JSON/non-object write fuzzing, GET-failure UI state, desktop `aria-hidden` on visible controls, in-flight race) applied to every new case at authoring time. | $0.00 / +5–10 s per `check` run. |
| **4** | **Optional steps get skipped (`breaks`, contamination, checklist, cross-suite)** | `breaks`, checklist, contamination, and cross-suite were all skipped in TR11C2/C3. Contamination was also skipped in TR9–TR11. Cross-suite was skipped in *every* run TR7–TR11C3. | Keep/revert, Quality bar, Baseline | **High.** Skipping `breaks` hid test-suite strength in TR11C2/C3; skipping contamination leaves benchmark integrity unverified. | **Free/deterministic:** (a) make contamination scan automatic inside `harness.py backup`/`check` (<1 s); (b) make `breaks` mandatory in Tier 1/2 (never skip); (c) **drop** cross-suite and manual checklist rows already covered by probes. | $0.00; +6–8 min local CPU for `breaks`, −10 min manual work from dropping cross-suite/redundant checklist. |
| **5** | **Parallel runs confound active time (not cache)** | `tr11c2` + `tr11c3` overlapped 21:34–21:48 UTC. `tr11c2` `test:all` took 45s/61s vs 28s/28s solo (+61%–118%); `tr11c3` `green` took 5.8 min vs 4.3 min in C3T1 at *lower* cost ($0.67 vs $0.79); `App.test.tsx` flaked once. **Cache check:** 0 TTL evictions (subagent gaps ≤88s < 300s; parent uses 1h cache). | Keep/revert (time gate), Baseline | **Medium.** Confounded TR11C3's +1.4 min time regression and caused a false test flake. Did *not* distort token/cache cost. | **Free/deterministic:** enforce serial execution in `harness.py` (lockfile in `~/repositories/shinobu-test-runs/.lock` during active arm runs and `breaks`), and record `parallel_overlap: bool` in `run.json`. | $0.00; prevents wasted reruns from load-induced flakes. |
| **6** | **Measurement & accounting drift** | `measure.py` printed 0.0 active time on TR7 A/B, C3T1 B, TR11C3 (now fixed in uncommitted `measure.py:88-93`, though `harness.py:498` still prints stale note). TR7/TR9/TR10 fold parent cost into phases; TR11/C3T1/TR11C2/C3 show a separate `parent` row (overstating TR11C2's merge saving: $0.46 naive vs $0.23 sheep-only). Case-2 probes counted as "12" (TR7) vs "9 + migration" (TR11C2). | Cost bar, Where to cut next, Baseline | **High — distorts cost-cut attribution.** Mixing parent-inclusive and sheep-only phase costs misstates how much H3 saved by 2×. | **Free/deterministic:** standardize `measure.py` to always emit both `whole_run` and `by_role` (parent always separate), pin schema version in `measure.md`, and keep v1/v2 probe counts fixed per case. | $0.00 / 0 min. |
| **7** | **Unrecorded inputs (`run.json` & prompt drift)** | `case-2` and `case-3` prompts changed at 22:12 UTC on 2026-12-14 after TR11C2/C3 ran, leaving no record in `run.json` (`{case, run, arms, created}` only). `harness.py prompts tr11c2` now prints the *wrong* prompt. | Keep/revert, Baseline | **Critical — invalidated TR11C2 & TR11C3.** Both runs tested only the merge, never the thin spec, because stale prompts overrode `plan-task`. | **Free/deterministic:** snapshot rendered `prompts/<arm>.txt`, `case.json` SHA256, `spec.md` SHA256, model/effort, and harness git SHA in `run.json` inside `cmd_new`. | $0.00 / <1 s. |
| **8** | **Review's `[minor]` findings are never followed up** | `current-task/log.md` across TR7, TR9, TR10, TR11, C3T1, TR11C2, TR11C3: **7/7 (9/9 with TR6/TR8) passed on round 1.** Real bugs (`tr7` bad body, `tr9`/`tr11` polling `try/catch`, `tr11c3` `aria-hidden` & Clear-chat race) were all tagged `[minor]` and ignored. | Quality bar, Where to cut next | **Critical — made a $0.12–$0.21/run quality gate ineffective.** `review` spotted real defects but failed to block them, costing probes & judge points. | **Free/deterministic (measurement) + rule fix (already uncommitted in `review-execution/SKILL.md:32`):** log `review_findings_by_severity` and `review_rework_triggered` in run summary; verify the new rule elevating data-loss, privacy, and `aria-hidden` defects to `[major]`/`[blocking]` actually triggers fixes. | $0.00 measurement; keeps `review` in the workflow and makes it earn its $0.12–$0.21/run. |
| **9** | **Judge reliability & 6× cost jump under v2** | v1 single-sample drifted +0.5 on TR7 B (3.0→3.5) and +0.2 on TR10 B (4.3→4.5), had 1 factual error in TR11C3 (`results_json`), and mis-logged model headers (`gemini`, `gemini-3.1-pro`). New v2 (`judge-cal/`) fixed factual errors (66 verified, 0 rejected) and tightened variance (range 0.0–0.25), **but** requires 6 fresh Neon calls/arm (3 samples × [cand + anchor]). | Keep/revert, Quality bar, Evaluation cost | **Critical — flips TR11C2.** v2 dropped TR11C2 B to 3.3 (Correctness capped at 2) vs TR7 B's 3.9, reversing the v1 +0.3 win. Running 6 calls on every arm blindly inflates eval cost. | **Free/deterministic (gating) + Paid/LLM:** gate v2 judge behind Tier 1 deterministic pass (never judge an arm that failed cost/probes); run 1 sample first as a quick check, expand to 3 samples + anchor only if within ±0.5 of the decision bar. | Saves **~$0.40–$1.40** and **10–25 min** on every Tier-1 reject. |
| **10** | **Human verdicts are often missing** | `TODO` / pending on TR6, TR7 (overview), TR11, TR11C2, TR11C3. Reports are 150–250 lines with no top-level decision summary. | Keep/revert, Baseline | **Medium.** Leaves rule changes uncommitted and blocks clean baseline promotion. | **Free/deterministic:** emit a 10-line **Decision Card** at the top of every report (cost vs Direct & baseline, v1/v2 probes, `breaks`, open review `[minor]`s, judge mean±range, one-line keep/revert prompt). | $0.00 / saves ~10 min of human reading per run. |
| **11** | **Cost reported as total, not waste diagnosis** | Reports show phase totals only. Raw transcripts reveal: 36%–46% cache writes, parent 1h cache premium ($0.16–$0.22), 432k–521k tool-result chars (3.4× Direct), and unseparated thinking/Bash-read volume. | Where to cut Shinobu's cost next | **High — hides the biggest cost levers.** Without token-type and tool-volume breakdowns, runs show *that* Shinobu missed 1× Direct, not *why*. | **Free/deterministic:** extend `measure.py` to output a **Cost Anatomy** table: dollar split (`output`, `cache_read`, `cache_write_5m`, `cache_write_1h`), cold-start vs growth cache writes, tool-result chars by tool (`Bash`, `Read`), and duplicate `Read` count. | $0.00 / <1 s. |
| **12** | **No quality-per-dollar attribution by phase** | `refactor` ($0.14–$0.21) made 0 edits in TR11 and 2 dead-code deletes in TR10; `review` ($0.12–$0.21) triggered 0 fixes in 9 runs; `parent` ($0.26–$0.43) is pure overhead. None of this is tracked per run. | Where to cut Shinobu's cost next | **High — hides ~$0.50–$0.85/run of low-ROI overhead.** Can't tell whether `refactor` or `review` earns its keep without logging what each actually changed. | **Free/deterministic:** record `refactor_lines_changed` (from git diff before/after refactor or transcript `Edit`/`Write` count) and `review_rounds` / `review_findings` in `measure` output. | $0.00 / <1 s. |
| **13** | **Evaluation spend is not tiered or gated** | H3 ran full arms + blind judges on Cases 1, 2, 3 ($8.39 in arms + ~$4–$7 orchestrator/judge) even though Case 1 (TR11) already missed its cost bar ($3.25 vs ≤$2.15) and lost 2 probes. `quick.py` exists ($0.20–$1.29) but was used only twice (`quick/history.tsv`). | Evaluation cost | **High — wastes 50%–70% of eval budget** on dead-on-arrival changes. | **Free/deterministic (protocol):** adopt 3-tier gating (§5): Tier 0 `quick.py` replay ($0.20–$1.30) → Tier 1 single-case full run + deterministic checks ($2.50–$3.50) → Tier 2 remaining cases + v2 judge only if Tier 1 passes. | Saves **$6–$10** and **~1.5 hours** per rejected rule change. |
| **14** *(new)* | **Untracked files missing from `rules.txt`** | `harness.py:156` runs `git diff HEAD -- workflow-runtime`, which ignores untracked files. In `tr11`, `tr11c2`, `tr11c3`, `workflow-runtime/rules/build-rules.md` was untracked (`??` in `git status`), so its entire body is **absent from `rules.txt`**. | Keep/revert, Baseline | **High — breaks reproducibility.** Cannot reconstruct the exact rules that produced TR11, TR11C2, or TR11C3 from `rules.txt`. | **Free/deterministic:** in `cmd_new`, include untracked files under `workflow-runtime/` (`git ls-files --others --exclude-standard workflow-runtime`) in `rules.txt` and store a SHA256 manifest of every file in `workflow-runtime/`. | $0.00 / <1 s. |
| **15** *(new)* | **Sunk/aborted runs & orchestrator cost uncounted** | TR3 hid $4.69 of aborted attempts; TR9 discarded a full first B attempt that hit the monthly spend limit; Opus orchestrator sessions are never measured. | Evaluation cost, Cost bar | **Medium.** Understates real evaluation spend by ~30%–50%. | **Free/deterministic:** log aborted run costs in `run.json` (`sunk_cost`) and optionally pass the orchestrator's transcript ID to `measure` as a separate `eval_overhead` row. | $0.00 / <1 s. |
| **16** *(new)* | **`breaks.py` regex fragility causes `breaks` to be skipped** | `NOT RUN` hit 10/15 breaks in TR11, 5/15 in TR10, and 18/19 in C3T1 A, forcing manual regex patching mid-run — the main reason `breaks` was skipped in TR11C2/C3. | Quality bar, Evaluation cost | **Medium.** Adds 10–20 min of manual friction per run and tempts operators to skip `breaks` entirely. | **Free/deterministic:** target `breaks.py` patterns at stable spec-fixed seams (route paths, SQL column/table names, exported `app` registration) and log `not_run` rate so brittle patterns get replaced. | $0.00 / saves 10–15 min manual patching per run. |

---

## 4. Past verdicts at risk

Re-evaluating the five most recent test-run conclusions against the gaps above:

| Run | Recorded verdict / headline | Risk level | Why it is at risk (or survives) | Recommended status |
|---|---|---|---|---|
| **TR9** (Case 1, `red` small-`it` rules) | **Revert:** *"Not better and cost more money"* ($3.72 vs $3.09; Judge 4.0 vs 4.0) | **Low (survives)** | Although $n=1$ and v1 judge, the +$0.63 (+20%) cost jump came mechanically from the rule generating 31 `it` cases instead of 8 (74k vs 61k output tokens) with zero probe or judge gain. | **Keep verdict (revert stands).** |
| **TR10** (Case 1, `refactor` v2 Phase 1) | **Keep:** *"Great, we will keep this change then"* ($2.55 vs $3.72; Judge 4.3 vs 4.0) | **High (at risk)** | **Confounded on both axes.** (1) Cost dropped −$1.17 because `a3245f7` reverted TR9's 31-case `red` rule and hit 0 handbacks, not because of `refactor` v2. (2) The +0.3 Overall / +0.5 CQ judge win came from `green` stochastically writing cleaner code (`usePolling.ts`, DB helpers, `retryError`), while `refactor` v2 only deleted 2 dead-code items. Subsequent runs (`tr11`: 0 edits; `tr11c3`: missed `routes/` layering & 600-line re-indent) confirm `refactor` v2 does not reliably move Code Quality. | **Downgrade to "inconclusive for `refactor` v2"** (verify via a $0.20 `quick.py refactor` replay on TR9/TR11C3 pre-refactor checkpoints if needed). |
| **TR11** (Case 1, H3: merged `plan+red` + thin `spec.md`) | **Recommend `revert`:** missed cost ($3.25 vs ≤$2.15), time (+1.9 min), Judge (4.0 vs 4.5) | **Medium (split)** | **Quality verdict survives; cost verdict does not.** Dropping Design from `spec.md` genuinely caused 2 probe failures (P5, P7) and naming drift (`queuePendingSessions`). However, $0.63 of the +$0.70 cost overrun was a one-off unrequested scratch prototype in `sheep-plan` that never repeated in TR11C2 or TR11C3 (where the merge *saved* $0.40 and $0.42). Also, `rules.txt` omitted `build-rules.md`. | **Split verdict:** thin-spec-without-Design **reverted**; `plan+red` merge **not refuted on cost** (needs prototype ban + Design link). |
| **TR11C2** (Case 2, H3) | **Headline:** *"H3 beat TR7 B on every measured axis"* ($2.57 vs $2.97; Judge 3.8 vs 3.5); Human verdict `TODO` | **Critical (WRONG / FLIPPED)** | **Four failures:** (1) Stale `case.json` prompt overrode the thin spec, so only the merge ran. (2) `breaks` was skipped. (3) Failed **0/3 v2 probes** (bad-body wipe, dead phone country code, silent load failure). (4) Under v2 judge calibration (`judge-cal/sev-1`), Correctness is capped at **2** and Overall drops to **3.3** — **losing to TR7 B's v2 mean of 3.9 by −0.6** (reversing the v1 +0.3 headline). (5) Naive phase table overstated merge saving ($0.46 vs $0.23 sheep-only). | **Invalidate headline.** Treat as a merge-only data point (−$0.40 total / −$0.23 sheep-only) with a **quality regression** (0/3 v2 probes, 3.3 v2 judge). |
| **TR11C3** (Case 3, H3) | **Headline:** *"Cheaper (−$0.42) and +1 probe, but −0.5 Judge Overall (3.5 vs 4.0)"*; Human verdict `TODO` | **High (at risk)** | (1) Stale `case.json` prompt overrode the thin spec. (2) −1.0 CQ came from `green` variance (`routes/` + `ChatDock`), compounded by 1 factual v1 judge error (`results_json`), an unverified model header (`gemini-3.1-pro`), and `breaks` skipped. (3) +1.4 min active time was confounded by parallel execution with `tr11c2`. (4) Failed **0/2 v2 probes** (`aria-hidden`, Clear-chat race) which `review` saw and passed as `[minor]`. | **Invalidate as an H3 quality verdict.** Only the −$0.42 merge cost saving is informative; quality is confounded by `green` variance and `review` severity. |

---

## 5. Proposed minimum protocol (cost-bounded)

The goal is **stronger verdicts for less money**: stop paying for multi-case runs and 6-call LLM judges on rule changes that fail cheap, deterministic checks first.

### 5.1 Tiered gating (stop early)

| Tier | What runs | Cost & time | Gate to advance (else **STOP & REVERT/FIX**) |
|---|---|---|---|
| **Tier 0: Local replay** *(for single-sheep rule edits: `red`, `green`, `refactor`, `review`)* | `quick.py <sheep>` on 1 saved checkpoint + deterministic check (`test:all`, diff inspection). Skip Tier 0 only for `plan` / `shinobu` / handoff changes. | **$0.20–$1.30** · **2–10 min** | Rule was visibly followed (no silent skip, no unrequested prototype, expected edit or finding produced) and cost did not jump >20%. |
| **Tier 1: Single-case canary** *(always run serially — no parallel arms)* | 1 Shinobu B arm on the **most sensitive case** for the change (Case 2 for general/UI/DB changes; Case 1 for old-test/red changes; Case 3 for architecture/layering) + **all free deterministic checks**: `measure`, `check` (v1+v2 probes), `breaks`, and automatic contamination scan. **No LLM judge yet.** | **$2.50–$3.20** · **22–28 min** (15m run + 10m local checks) | Must pass ALL: (a) `test:all` ×2 green, `check`/`typecheck` clean, 0 contamination; (b) **0 regressions** on v1+v2 probes and `breaks` (≤ baseline misses); (c) **cost within target** (e.g., ≤ baseline, or within 10% if targeting quality). |
| **Tier 2: Confirm & judge** *(only if Tier 1 passes)* | (a) Run **1 v2 judge sample** on Tier 1 arm + anchor (~$0.15). If within ±0.5 of the bar, expand to **3 samples + anchor** + `judge-verify`. (b) For pipeline/cost changes, run 1 additional case (Case 2 or Case 3, serially) with the same deterministic checks. (c) Run a **2nd sample ($n=2$)** on the canary case **only** if Tier 1 cost delta is <20% or judge delta is ≤0.5 (within noise). | **+$0.50–$3.50** · **+15–35 min** | Keep if: deterministic gates hold across tested cases, cost moves in the intended direction outside noise, and v2 judge mean does not regress beyond anchor drift / sample range. |

### 5.2 Sample size & Direct baseline cadence

- **Default $n = 1$ in Tier 1** to kill bad changes cheaply; escalate to **$n = 2$** only on borderline keep decisions (<20% cost delta or ≤0.5 judge delta). Never spend $n = 3$ on a change that already failed Tier 1.
- **Direct baseline cadence:**
  - Run **one** canonical Claude Code Sonnet 5.5 Direct arm on **Case 3** immediately (~$1.30–$1.80) so all three cases have a real 1× Direct bar.
  - Thereafter, do **not** run Direct on every test run. Refresh **1 Direct canary** (Case 2) only when the implementation model, Claude Code major version, or pricing table changes. If the canary drifts >15% in cost or >0.5 on v2 judge, refresh Cases 1 and 3.

### 5.3 Required vs optional vs dropped checks

| Check | Status | Free or paid? | Why |
|---|---|---|---|
| `test:all` ×2, `check`, `typecheck` | **Required (Tier 1)** | Free / deterministic (~2 min) | Catches flakes and build/lint regressions. |
| v1 + v2 probes (with reusable invariant checks on new cases) | **Required (Tier 1)** | Free / deterministic (~30 s) | Primary correctness gate; catches spec and known open-spec defects. |
| Contamination grep on backed-up transcripts | **Required (Tier 1, automated in `harness.py`)** | Free / deterministic (<1 s) | Zero cost; eliminates benchmark-leak doubts. |
| `breaks` (serial, with `NOT RUN` resolved) | **Required (Tier 1)** | Free / deterministic (~6–8 min) | Only objective measure of test-suite strength (caught Direct's M14 & C3T1 gaps). |
| `measure` with Cost Anatomy & phase-effectiveness fields | **Required (Tier 1)** | Free / deterministic (<1 s) | Exposes *where* money went and whether `refactor`/`review` did work. |
| v2 LLM judge + anchor + `judge-verify` | **Gated (Tier 2 only)** | Paid / LLM (~$0.15–$0.70) | High signal under v2 (0 rejected claims), but wasted on arms that fail Tier 1. |
| 10-line Decision Card at top of report | **Required** | Free / deterministic | Enables fast human verdict (eliminates `TODO` backlog). |
| Manual requirement checklist (`evaluator.md`) | **Partial / non-probe rows only** | Manual (~3 min) | Probe-backed rows are redundant; only check the 2–3 non-probe rows (e.g., prompt tone, scope). |
| Cross-suite run (arm A's tests on arm B's code) | **Dropped from default** | High manual effort | Skipped in 7/7 recent runs; superseded by probes + `breaks`. Keep as optional deep-dive only. |

### 5.4 What `run.json` and `measure.py` must record

- **`run.json` (written by `harness.py new`):**
  - `case`, `run`, `arms`, `created`, `harness_sha` (`git rev-parse HEAD` of repo), `model`, `effort`, `parallel_overlap` (bool, checked via lockfile).
  - `case_json_sha256`, `spec_sha256`, `rules_sha256` (hash of all tracked **and untracked** files under `workflow-runtime/`).
  - `prompts`: exact rendered prompt text per arm (or `prompts/<arm>.txt` saved in the run folder).
  - `sunk_cost`: USD of any aborted/restarted attempts for this run.
- **`rules.txt`:** `git rev-parse HEAD` + `git diff HEAD -- workflow-runtime` **plus** full contents of any untracked files under `workflow-runtime/`.
- **`measure.py` output (always standardized, parent never folded into sheep phases):**
  - **Dollar split by token type:** `cost_output`, `cost_cache_read`, `cost_cache_write_5m`, `cost_cache_write_1h`, `cost_input` (total and per role).
  - **Cache cold-start vs growth:** `first_call_cw_cost` vs `subseq_cw_cost` per role.
  - **Tool-output bloat:** total result chars by tool (`Bash`, `Read`, `Grep`) and duplicate `Read` file count across roles.
  - **Phase effectiveness:** `refactor_edits` (count of `Edit`/`Write` calls in `sheep-refactor`), `review_rounds`, `review_findings` (`major` / `minor` / `nit` counts from `log.md`), and `handback_cost`.

### 5.5 Expected cost and time per decision vs today

| Scenario | Current protocol (with v2 judge) | Proposed minimum protocol | Savings |
|---|---|---|---|
| **Single-sheep rule change that fails** | ~$4.00–$6.00 · 45–65 min | **$0.20–$1.30 · 5–10 min** (stopped at Tier 0) | **−75% to −95% $** · **−80% time** |
| **Pipeline rule change that fails** (e.g. TR11 H3) | ~$12.00–$16.00 · 2.0–2.5 h (3 cases + judge) | **$3.00–$4.00 · 25–30 min** (stopped at Tier 1; no judge, no C2/C3) | **−75% $** · **−78% time** |
| **Pipeline rule change that passes (Keep)** | ~$12.00–$16.00 · 2.0–2.5 h (with weak $n=1$ evidence) | **$7.00–$10.00 · 55–75 min** (Tier 1 + 2nd case + gated v2 judge; +$2.80 only if borderline $n=2$) | **−35% to −45% $** · **−50% time** (and stronger verdicts) |

---

## 6. Settled decisions & remaining checks (2026-12-16)

1. **Evaluation budget (decided: yes):** Cap rejected rule changes at **~$3–$4** (Tier 1) and confirmed keeps at **~$7–$10** (Tier 2), escalating to $n = 2$ only on borderline results (<20% cost delta or ≤0.5 judge delta).
2. **Case 3 Direct baseline (decided: yes):** Run **one** canonical Claude Code Sonnet 5.5 Direct arm on Case 3 (~$1.30–$1.80) so all three cases have a real Direct cost and quality bar.
3. **Full-workflow quality scope (decided: keep `refactor` and `review`):** Do **not** drop `sheep-refactor` or `sheep-review` to chase cost — quality must be tested across the full workflow. Note that `review-execution/SKILL.md:32` already has an uncommitted rule elevating data-loss, silent-overwrite, privacy, and `aria-hidden` defects to `[major]`/`[blocking]` (not yet test-run).
4. **Pipeline Cost Bar (clarified):** Pipeline overhead alone ≤ 1.0× Direct ⇒ **total Shinobu cost ≤ ~2.0× Direct** (less is better; even >2.0× is acceptable when quality is ensured).
5. **v2 judge baselines (decided: yes):** Freeze and use the v2 calibration baselines (`judge-cal/`: TR7 B **3.9**, TR10 B **4.4**, C3T1 B **4.3**) going forward; stop comparing new runs against v1 numbers. The first wave of tests succeeded in cutting cost, raising quality, and making Shinobu smaller and easier to maintain.

### Verification of 3B & 3C in current `workflow-runtime/` (uncommitted on top of `f09bc06`)

| Lever | Already implemented? | Exact status in `workflow-runtime/` |
|---|---|---|
| **3B — H3 `plan+red` merge** | **Yes** | `plan-task/SKILL.md:27` + `shinobu.md:34` (`plan: done → green`). |
| **3B — Keep settled Design reachable from `green`** | **Yes** | `## Constraints` added to `plan-task/SKILL.md:25`, `task-format.md:9,21-22`, and `green-implementation/SKILL.md:8`. |
| **3B — Cap test-file verbosity / mega-`it()`s** | **Yes** | `red-implementation/SKILL.md:14-15` (roughly ≤ 50–60 lines per `it()`, no mid-`it()` resets) + `review-execution/SKILL.md:22`. |
| **3B — Forbid throwaway scratchpad prototypes** | **No** | `plan-task/SKILL.md:27` says *"Never edit implementation source"*, which TR11's `sheep-plan` obeyed by copying the worktree to its scratchpad and building a $0.63 prototype there. No rule forbids scratchpad prototypes yet. |
| **3B — Trim `Bash` / test-runner stdout bloat** | **No** | Nothing caps verbose `pnpm test:all` stdout (currently 356k–420k `Bash` chars/run). |
| **3C — Hand a file/line map from `plan+red` to `green`** | **No** | Neither `plan-task/SKILL.md`, `task-format.md`, `shinobu.md`, nor `green-implementation/SKILL.md` passes a "where things are" file/line map to `green` (`task-format.md:11` forbids invented file names, so `green` still starts cold). Mode A (`sheep-build`) was removed. |
