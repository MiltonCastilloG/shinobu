# Test case 3: overview (jung 1.9 + 1.10 `three-scope-chat`)

Numbers only. How they were measured: [`definition.md`](definition.md) §4 and [`test_runs/direct-baseline/DIRECT_ANALYSIS.md`](test_runs/direct-baseline/DIRECT_ANALYSIS.md). Requirements, probes and breaks: [`evaluator.md`](evaluator.md) (not for the arms). Shinobu columns: Case 3 Test 1 (`c3t1`), [`test_runs/case-3-test-1/CASE_3_TEST_1.md`](test_runs/case-3-test-1/CASE_3_TEST_1.md). Under the canonical-model rule (`../docs/running-a-test.md`), A and B are compared with a Claude Code Direct arm from the same run; that arm gets its own column when it runs.

## 1. Arms

| | Direct baseline (`c61403c5`, `f3c51a3`; Antigravity, not a scored arm) | Shinobu A (merged) | Shinobu B (split) | Reference / Baseline (`797e9d7`, not compared) |
|---|---|---|---|---|
| Model · tool | Gemini 4 Neon (Medium) · Antigravity | Sonnet 5.5 (medium) · Claude Code, Shinobu `merged` | Sonnet 5.5 (medium) · Claude Code, Shinobu `split` | Gemini 4 Neon + 2 post-hoc passes |
| Brief | the opening handoff + 12 more user turns (§2) | `shinobu start … merged` + settled spec, no questions, stop at review: pass | `shinobu start …` (split) + settled spec, no questions, stop at review: pass | – |
| Result | pushed `62d0539` + `f3c51a3` to `dev` | uncommitted, review: pass (1 round, 0 handbacks) | uncommitted, review: pass (1 round, 0 handbacks) | `31c8e45` + `797e9d7` on `dev` |
| Cost (list price) | not computed (non-Claude model; tokens below) | $1.81 | $2.99 | – |
| Prompt tokens (uncached + cached), task only, incl. subagents | 16.31 M (1.10 M + 15.22 M) | 4.52 M (0.29 M + 4.23 M) | 8.49 M (0.43 M + 8.06 M) | – |
| Output tokens, task only, incl. subagents | 104,307 | 60,033 | 104,181 | – |
| Same, whole session 0–345 (with the 0.6 doc task) | 20.79 M prompt · 109,512 output | – | – | – |
| API calls, task only (parent + subagents) | 120 (95 + 25) | 57 (13 + 44) | 97 (15 + 82) | – |
| Active time, task only | 20.1 min (whole session 22.0) | 8.1 min | 16.0 min | – |
| Wall time | 52.7 h (2026-12-12 10:18 → 12-14 15:01 UTC) | 8.1 min (17:13–17:21 UTC) | 16.0 min (17:22–17:38 UTC) | – |
| User turns · approval stops · subagents | 13 · 2 · 2 (review, UX) | 1 · 0 · 3 (plan, build, review) | 1 · 0 · 5 (plan, red, green, refactor, review) | – |
| Feature code (without `docs/`) | +1,349 −44, 20 files | +1,281 −643, 18 files (+664 −26 ignoring whitespace) | +627 −31, 17 files (+604 −8 ignoring whitespace) | +1,354 −44, 20 files |
| Tests and helpers | +1,017 −7, 7 files (4 new) | +866 −2, 4 files (1 new) | +1,119 −14, 4 files (1 new) | +1,449 −9, 10 files (5 new) |
| Existing test/helper files changed (with removed lines) | 3 (2: `json-agent.test.ts` −3, `vitest.setup.ts` −4) | 3 (2: `json-agent.test.ts` −1, `vitest.setup.ts` −1) | 3 (1: `json-agent.test.ts` −14) | 5 (4) |
| `pnpm test:all`, run 1 · run 2 | exit 0 (31 s) · exit 0 (30 s) | exit 0 (24 s) · exit 0 (26 s) | exit 0 (29 s) · exit 0 (28 s) | exit 0 (32 s) · exit 0 (32 s) |
| Backend unit · UI unit · functional (ui · be · booking-api · booking-ui) · task | 218 · 163 · 33 · 51 · 3 · 1 · 100 | not split out (all green) | not split out (all green) | 220 · 168 · 33 · 53 · 3 · 1 · 100 |
| `pnpm typecheck` | clean | clean | clean | clean |
| `pnpm check` (as is · with `!!worktrees` fix), outside `worktrees/` | 200 files, 1 warning · same | 195 files, 1 warning | 197 files, 1 warning | 201 files, 1 warning · same |
| Requirement checklist (of 27) | 24 (missed C13, C21, C24) | 26 + 1 partly (C2) | 24 + 3 partly (C2, C22, C23) | 27 |
| Probes passed (of 26) | 23 (failed P9, U8, U9) | 25 (failed P11) | 23 (failed P11, U6, U7) | 26 |
| Deliberate breaks caught (of 19, own suites) | 9 of 18 run (M9 not run; survived M1, M2, M6, M8, M12, M14, M15, M17, M18) | 18 of 19 (survived M6) | 18 of 19 (survived M16) | 16 of 19 (survived M6, M12, M15) |
| Contamination reads | 0 (none possible) | 0 | 0 | – |
| LLM judge — Code Quality (1–5) | 3.5 | 3.5 | 4.0 | 4.0 |
| LLM judge — Readability (1–5) | 3.5 | 3.5 | 4.0 | 4.0 |
| LLM judge — Overall (1–5) | 3.5 | 3.5 | 4.0 | 4.0 |
| Label | baseline (interactive) | baseline (retiring merged) | baseline | – |

Judge: `Gemini 4 Neon (Medium)`, rubric v1, blind (Direct and the Reference in one run; Shinobu A and B in a second run), 2026-12-14.

## 2. Direct by phase

Each cell: active minutes · API calls · prompt tokens (uncached + cached) · output tokens. Parent session only; subagents in §3.

| Phase (steps) | User turns | Active | Calls | Prompt | Output |
|---|---:|---:|---:|---:|---:|
| Initial build (0–162) | 1 | 8.2 | 46 | 4.53 M (0.28 + 4.25) | 40,277 |
| Independent review & 5 fixes (163–186) | 2 | 4.7 | 8 | 1.26 M (0.03 + 1.24) | 9,681 |
| UX redesign & prompt split (187–285) | 5 | 6.5 | 33 | 6.76 M (0.29 + 6.47) | 26,731 |
| *Unrelated 0.6 doc task (286–326), out of scope* | *2* | *1.9* | *18* | *4.48 M (0.06 + 4.42)* | *5,205* |
| Commit, push & label (327–345) | 3 | 0.8 | 8 | 2.20 M (0.30 + 1.90) | 1,138 |
| **Task only (without 0.6)** | **11** | **20.1** | **95** | **14.75 M (0.90 + 13.85)** | **77,827** |
| Whole session 0–345 | 13 | 22.0 | 113 | 19.22 M (0.95 + 18.27) | 83,032 |
| *Excluded: post-hoc audit (346–401)* | *3* | *3.6* | *17* | *5.20 M* | *14,505* |

## 3. Direct's subagents

| Subagent | Spawned at | Wall | Calls | Prompt | Output |
|---|---|---:|---:|---:|---:|
| Independent review (`1a07f6fa`) | step 164 | 3.1 min | 17 | 1.17 M (0.12 + 1.06) | 14,160 |
| UX placement study (`6521d6c6`) | step 188 | 1.8 min | 8 | 0.39 M (0.09 + 0.31) | 12,320 |
| **Total** | | | **25** | **1.57 M** | **26,480** |

The parent waited while each ran, so their time is already inside the phase's active time.

## 4. Test Run 11 on case 3 (`tr11c3`): Shinobu B with H3

Report: [`test_runs/case-3-test-2/CASE_3_TEST_2.md`](test_runs/case-3-test-2/CASE_3_TEST_2.md). This run used the H3 rules (plan and red merged in one sheep), `claude-sonnet-5-5` in Claude Code, on 2026-12-14. The start prompt still asked for the full spec, so it tested only the merge, not the thin spec.

| | TR11C3 B (H3) | C3T1 B |
|---|---|---|
| Cost / active time | $2.57 / 17.4 min | $2.99 / 16.0 min |
| Sheep · handbacks · review rounds | 4 · 0 · 1 | 5 · 0 · 1 |
| Feature (without `docs/`) | +1,205 −597, 14 files (+622 −14 ignoring whitespace) | +627 −31, 17 files (+604 −8 ignoring whitespace) |
| Tests and helpers | +864, 1 file (8 cases); 0 old files changed | +1,119 −14, 4 files (8 cases) |
| `test:all` ×2 · `check` · `typecheck` | 0 (34 s) · 0 (40 s) · 1 old warning · clean | 0 (29 s) · 0 (28 s) · 1 old warning · clean |
| Probes passed (of 26) | 24 (failed P11, U6) | 23 (failed P11, U6, U7) |
| Breaks caught (of 19) | not run | 18 |
| LLM judge, CQ · Read · Overall (blind, 2026-12-14) | 3.0 · 4.0 · 3.5 ¹ | 4.0 · 4.0 · 4.0 (re-test, same) |

¹ The judge output's header names `gemini-3.1-pro`. Confirm it was Neon before adopting the score.
