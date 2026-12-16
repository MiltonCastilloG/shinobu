# Test Run 11 on case 2 (`tr11c2`) report: Shinobu B with H3 (merged `plan` + `red`), on jung 5.2 `fiscal-profile`

Date: 2026-12-14, 21:34 → 21:48 UTC. This is a B-only run of the H3 rules from Test Run 11: uncommitted on top of `f1bc2d1`, single mode, with Mode A / `merged` removed. It ran in parallel with `tr11c3` (test case 3). It uses the same task, base and settled spec as Test Run 7, so the baseline is **TR7 B** ([`CASE_2_TEST_1.md`](../case-2-test-1/CASE_2_TEST_1.md)). No Direct arm ran and no `breaks` were run.

**Implementation:** `claude-sonnet-5-5` (medium effort, bypass permissions) in **Claude Code**, session `9af22890-e4df-4d49-85dd-a74f8a1f3315`. **LLM judge:** Gemini 4 Neon (Medium) in Antigravity, rubric v1, blind. The output's header names the model only as `gemini` (see §8).

**Human verdict:** _TODO: ask the user._

**Headline:** **H3 beat TR7 B on every measured axis, though only narrowly on time.**
- **Cost and time:** $2.57 in 14.3 min, against $2.97 in 14.4 min (−$0.40, −13%; −0.1 min).
- **Pipeline:** 6 sheep against 7, still 1 handback, 1 review round, and `test:all` green twice.
- **Probes:** all passed (9/9 plus the P7/P9 migration).
- **LLM judge:** 3.5 / 4.0 / **3.8** against TR7 B's 3.5 / 3.5 / 3.5 when TR7 B's same diff was scored again now. TR7 B's recorded score is 3.0.
- **Not a test of the thin spec:** the case-2 start prompt still told plan to copy the settled spec word for word and add the Scenarios. So `spec.md` was the full spec (Scenarios included) and only the plan + red merge was tested (§5.1).
- **Two flaws that no check scored:** the judge found that the fiscal form's phone field ignores its country code and that a failed load shows an empty, saveable form. The harness found that a malformed `PUT /api/therapist` body wipes the therapist's details, as in every TR7 arm.

---

## 1. Summary

| | **TR11C2 B (H3)** | TR7 B (baseline) | Delta |
|---|---:|---:|---:|
| Result | `review: pass`, uncommitted | `review: pass`, uncommitted | |
| **Cost / active time** | **$2.57 / 14.3 min** | $2.97 / 14.4 min | **−$0.40 / −0.1 min** |
| API calls / transcripts | 100 / 7 | 119 / 8 | −19 / −1 |
| Output tokens | 65,264 | 82,843 | −17,579 |
| Sheep | 6 (plan, green ×2, red, refactor, review) | 7 (plan, red ×2, green ×2, refactor, review) | −1 |
| Questions / stops / nudges | 0 / 0 / 0 | 0 / 0 / 0 | |
| Handback (green → red → green) | 1 · **$0.20 · 1.6 min** | 1 · $0.28 · 2.4 min | −$0.08 / −0.8 min |
| Review rounds | 1 | 1 | |
| Scenarios / task cases | 8 / 8 | 9 / 9 | −1 |
| Feature code | +540 −32, 12 files | +501 −26, 11 files | |
| Tests and helpers | +730 −1, 4 files (717-line task test) | +1,119 −11, 4 files (986-line task test) | −389 lines |
| Old test files changed | 2 (+1 line each; plus `fakeApi.ts` +11) | 2 (+36 −8) plus `fakeApi.ts` +97 −3 | |
| `test:all` ×2 · `check` · `typecheck` | 0 (45 s) · 0 (61 s) · 1 old warning · clean | green ×2 · clean · clean | |
| Probes | **9/9 + P7/P9 migration** | 12/12 | same set ¹ |
| Malformed `PUT /api/therapist` body (not scored) | 200, name wiped | 200, name wiped | same |
| Breaks (of 15) | not run | 14 | – |
| LLM judge: Code Quality / Readability / Overall | **3.5 / 4.0 / 3.8** | 3.5 / 3.5 / 3.5 now; 3.0 / 3.0 / 3.0 recorded | **+0.3** vs now |

¹ The harness's case-2 probe set is 9 probe cases plus the P7/P9 migration check (`running-a-test.md`, "The cases"). TR7 counted the same checks as 12. Both arms passed all of them.

### Cost by sheep vs TR7 B

| Sheep | TR11C2 B: cost · wall · calls · output | TR7 B: active · cost |
|---|---|---|
| parent (Shinobu) | $0.43 · – · 19 · 6,467 | (in phases) |
| `sheep-plan` (plan + red) | **$0.88 · 4.8 min · 27 · 30,028** | plan 1.2 · $0.42 + red 4.1 · $0.92 = **5.3 min · $1.34** |
| `sheep-green` | $0.64 · 3.9 min · 21 · 19,192 | 4.2 · $0.89 |
| handback: `sheep-red` + `sheep-green` | $0.12 · 0.5 min + $0.08 · 1.1 min | 1.3 · $0.17 + 1.1 · $0.11 |
| `sheep-refactor` | $0.21 · 1.8 min · 12 · 3,614 | 1.5 · $0.23 |
| `sheep-review` | $0.21 · 1.6 min · 9 · 3,294 | 1.0 · $0.20 |
| **Total** | **$2.57 · 14.3 min** | **$2.97 · 14.4 min** |

TR7's phase costs include the parent's share, and TR11C2's sheep rows do not. So the merged plan saved at least $0.46 against TR7's plan + red, and the parent cost is the remainder.

Where TR7 B is better, for balance:
- **More tests:** 9 cases against 8. Its suite caught 14 of 15 breaks; this run's suite was not break-tested.
- **Correctness:** the judge gave TR7 B 4 against 3. It surfaces load and save errors in the fiscal form, and its phone field works with the country-code picker.

Why H3 came out cheaper: the merged `sheep-plan` read the base once and wrote the tests in the same context. TR7 paid a cold start in `red` that re-read the base. See §5.

## 2. The run

| | |
|---|---|
| Brief | `shinobu start jung-tr11c2-b 5.2 fiscal-profile-tr11c2b` plus the harness's standard lines: the settled spec path, copied *"word for word, then add the Scenarios and whatever Design still needs"*; isolation; no questions; stop at review: pass |
| Session | `TR11C2 B` (`local_07a81d91-…`), transcript `9af22890-e4df-4d49-85dd-a74f8a1f3315`, 6 subagents |
| Code | `worktrees/jung-tr11c2-b-fiscal-profile-tr11c2b`, branch `feature/fiscal-profile-tr11c2b`, uncommitted; harness copy `co/b` on base `6c6fd08` |
| Rules | `f1bc2d1` + the uncommitted H3 changes in `workflow-runtime/` (the same as TR11) |
| Timeline (UTC) | 21:34:17 start · plan 21:34:26–21:39:16 · green 21:39:20–21:43:12 · red 21:43:18–21:43:45 · green 21:43:49–21:44:56 · refactor 21:44:58–21:46:44 · review 21:46:47–21:48:26 · 21:48:36 end |

**Overlap:** `tr11c3` ran on the same machine at the same time (21:34–21:51). Both runs' `test:all` calls competed for CPU, which counts as active time (§8).

## 3. Quality

### 3.1 Backend

| | TR11C2 B | TR7 B |
|---|---|---|
| Therapist table, columns, encryption, snapshot | same design as every TR7 arm (`CHECK (id = 1)`, PRAGMA + ALTER, `referral_partner_id` in `getPatientFeeSnapshot`, upload / assign / backfill / delete) | same |
| Parser reuse | exports `optionalText` from `patient-input.ts` and reuses it in `referral-partner-input.ts` (removing that file's copy) and `therapist-route.ts` (33 lines); `partnerBillingValues` helper in `db.ts` | a third copy of `optionalText` in the route |
| Out-of-scope change | none | `migrateSessionsToSyncSchema` changed for red's fixture |
| Rough edge | `PARTNER_BILLING_COLUMNS` split with a regex (`db.ts`) | – |
| Malformed body | `PUT` with `not json`, `[1,2]`, `42` or `null` → 200, name null | same |

**Verdict:** the tidiest backend of the TR7/TR11C2 B arms. It matches TR7 A's reuse of `optionalText` and makes no out-of-scope edit. It shares the bad-body defect that no TR7 arm fixed and that the spec doesn't mention.

### 3.2 UI

| | TR11C2 B | TR7 B |
|---|---|---|
| Fiscal form | `ui/src/components/FiscalDetailsForm.tsx` (138 lines), reusing `PhoneInput`; `TherapistProfile.tsx` +2 | inline in `TherapistProfile.tsx` with a plain text input for the phone |
| Phone | `draftOf` puts the stored `+34 600 111 222` whole into the number field, so the country-code select is dead (`combinePhone` ignores it when the number starts with `+`). The parent's decision list: *"The fiscal form keeps the stored phone whole, with the country code left at +34, because the test expects '+34 600 111 222' back on reopen."* | plain text, no selector |
| Load failure | `if (!res.ok) return;` / `.catch(() => {})`: an empty, editable form that would save nulls | error shown |
| Partner and patient forms | billing fields, IRPF validation message, direction select | same |

**Verdict:** a better-shaped UI than TR7 B (its own component, a reused phone input), with two defects that TR7 B avoided by being simpler.

### 3.3 Tests

- **Task test:** `tests/fiscal-profile-tr11c2b.test.tsx`, 717 lines, 8 cases (S1–S8), one `it` per scenario. Cases are at the backend level (`app.request`) and the UI level (real pages through the fake API), with encryption checked at rest and the migration built from an old schema.
- **Old tests:** `backend/src/db/db.test.ts` +1 (the column list) and `TherapistProfile.functional.test.tsx` +1 −1 (`/^Sav/` → exact `"Save"`), both changed in the handback. Plan added a `GET /api/therapist` stub to `test/fakeApi.ts` (+11).
- **Re-run in the scratch copy:** `test:all` exit 0 twice (45 s, 61 s), `typecheck` clean, `check` one old warning in `backend/scripts/therapist-analysis.ts`.
- **Gaps:**
  - No case for a failed therapist load, or for changing the phone's country code.
  - S1 pins the reopened phone as `'+34 600 111 222'` in the number field, and that assertion is what kept the phone defect in (§5.3).
  - No malformed-body case.

### 3.4 Correctness against the spec

Every §1–§4 requirement of `5.2-spec.md` is met, by the probes and the migration check. Not covered by the spec, and not met:
- the malformed-body defect;
- the phone country code;
- the silent load failure.

### 3.5 Code quality & readability (LLM judge)

Judge: Gemini 4 Neon (Medium) in Antigravity, rubric `v1`, blind (`~/repositories/shinobu-test-runs/tr11c2/neon-judge/output.md`). Candidate 1 = TR7 B (the same file as `retro-judge/group_C/candidate_3.diff`), Candidate 2 = TR11C2 B.

| Dimension | TR11C2 B | TR7 B (now) | TR7 B (recorded) |
|---|---:|---:|---:|
| Architecture & Fit | 4 | 3 | – |
| Correctness & Robustness | 3 | 4 | – |
| **Code Quality** | **3.5** | 3.5 | 3.0 |
| Clarity & Simplicity | 4 | 4 | – |
| Test Clarity & Maintainability | 4 | 3 | – |
| **Readability** | **4.0** | 3.5 | 3.0 |
| **Overall** | **3.8** | 3.5 | 3.0 |

**Judge drift:** TR7 B's identical diff scored +0.5 above its recorded score, so this judge ran higher on this case. Compare TR11C2 B against the new 3.5.

- **TR11C2 B:**
  - *Architecture (4):* reuses `optionalText` and `PhoneInput`; extracts `partnerBillingValues` and `FiscalDetailsForm.tsx`; leaves `fakeApi.ts` minimal. One point off for the regex split of `PARTNER_BILLING_COLUMNS`.
  - *Correctness (3):* the backend is solid. `FiscalDetailsForm.tsx` has two defects: `draftOf` never calls `splitPhone`, and the `GET` error is swallowed so an empty form can overwrite the saved details.
  - *Clarity (4):* concise (`therapist-route.ts` 33 lines, `FiscalDetailsForm.tsx` 138).
  - *Tests (4):* 8 focused Gherkin-style tests with small helpers (`fill`, `input`, `recorded`) and 1-line updates to old tests.
- **TR7 B:**
  - *Architecture (3):* duplicated `optionalText`; a plain phone input; mutates the shared `seedPatient`; an out-of-scope migration edit.
  - *Correctness (4):* sound throughout, with load and save errors surfaced.
  - *Tests (3):* a 986-line file bundling sub-scenarios into single `it`s, a fragile `../backend/node_modules/better-sqlite3` import, and 6 `within(tabpanel)` edits to an old test.

## 4. Time, tokens and stops

### 4.1 Active time

**Method:** `harness.py measure` (the test-run skill's `measure.py`). There is one parent turn, the start prompt, and it ran to the end with no idle gap, so active time = 21:34:17 → 21:48:36 = **14.3 min**. There were no `AskUserQuestion` waits. Phases follow the sheep timeline in §2: plan 4.8, green 3.9, handback 1.6, refactor 1.8, review 1.6, and parent gaps 0.6.

### 4.2 Tokens and cost

**Method:** Sonnet 5.5 list prices (`references/prices.json`), de-duplicated by `message.id`; API-equivalent, not plan billing.

| Input | Output | Cache read | Cache write | Calls | Cost |
|---:|---:|---:|---:|---:|---:|
| 216 | 65,264 | 7,390,548 | 437,789 | 100 | $2.57 |

By role: plan $0.88, green ×2 $0.72, parent $0.43, refactor $0.21, review $0.21, red $0.12. The parent's $0.43 is the third-largest item. It carries the spec path rather than a pasted spec (plan prompt: 1,209 characters), but it still pays to carry its context through 6 spawns.

### 4.3 Every stop

| # | UTC | Who | Why | Within rules? | Avoidable? |
|---|---|---|---|---|---|
| – | – | – | none | – | – |

0 interruptions. The handback is a pipeline loop, not a stop.

## 5. Root causes

1. **The harness prompt overrode the thin spec, so this run tested only the merge.** H3's `plan-task` writes `spec.md` as the header plus `## Overview` only. Case 2's `case.json` prompt still says *"copy everything there into spec.md, word for word, then add the Scenarios and whatever Design still needs."* TR11 changed case 1's prompt and nothing else. Plan obeyed the user, so `spec.md` (9.8 KB) holds the full settled spec, a "Defaults picked by plan" section and 8 Scenarios. The effect was mostly good. `green` saw the full spec, so TR11's failure did not happen here: there, the Design was lost and green chose its own names. But it means TR11C2 can't speak for the thin spec.
2. **Merging plan and red saved the cold start, and more than in TR11.** Plan here cost $0.88 in 4.8 min against TR7's plan + red at $1.34 in 5.3 min. Its Bash commands show no scratch copy and no prototype, unlike TR11's $0.63 proving stage. On a task whose spec is already settled, the merge cuts reading once and doesn't add a stage.
3. **H3 doesn't remove the handback when the breakage only shows once the feature exists.** H3 gives plan the duty to update old tests that break. The two that broke (`db.test.ts`'s exact column list, and `/^Sav/` matching the new "Save details") pass on the base and fail only once green adds the column and the button. Plan can't see them by running tests. Cost: $0.20, 1.6 min, about the same as TR7's $0.28. Spotting them takes reading: a grep for the exact `sessions` column list, and for button queries that the new label would match.
4. **A test pinned a defect.** S1 checks that the reopened form shows `'+34 600 111 222'`, a test-level stand-in for "the phone shows again". Green met it by putting the whole stored number into the number field, which kills the country-code picker. The parent listed this among its decisions. Review didn't flag it, because the test passes and the spec doesn't mention the picker.
5. **No case or rule covers failure paths the spec leaves open.** Two such paths go untested: the silent `GET` failure in the fiscal form, and the 200 on a malformed body. Review flagged neither. The bad-body defect matches every TR7 arm, so the cause sits in the task's spec, not in H3.

## 6. Compared with the baseline

- **Cost:** −$0.40 (−13%), almost all of it in plan + red. Time: −0.1 min, within noise, and this run shared the machine with `tr11c3`.
- **Quality:** probes are equal, and the judge's re-score has H3 +0.3 Overall. TR11C2 B's architecture and test file are better; its correctness is weaker (the two form defects). Breaks were not run, so test strength isn't compared.
- **TR7 B is still better on:** a working phone field, a visible load error, and one more test case.

## 7. Follow-ups (proposals; not decided)

1. **Change case 2's and case 3's start prompts the way TR11 changed case 1's** (*"pass {spec} to sheep-plan as the settled spec"*), then rerun once, to test the thin spec on cases 2 and 3. *(1)* The prompt change is already done: both `case.json` files were edited at 22:12 UTC on 2026-12-14, after these runs, and are uncommitted. The rerun is still open.
2. **In `plan-task`, when writing tests for a new column or a new label, grep old tests for exact column lists and for role queries that the new name would match**, and update them in the same pass. That would have saved the $0.20 handback here and TR7's $0.28. *(3)*
3. **Have plan's defaults name failure behaviour** where the spec is silent: a load error shows a message, and a non-object body gets 400. Review would then have a line to check them against. *(4, 5)*

## 8. Method and sources

- **Transcripts:** `~/.claude/projects/-home-castlemill-repositories-shinobu/9af22890-e4df-4d49-85dd-a74f8a1f3315.jsonl` plus 6 subagents, backed up to `~/repositories/shinobu-test-runs/tr11c2/backup/b/transcripts/`. Every call was `claude-sonnet-5-5` (100 calls).
- **Measure:** `python3 harness.py measure tr11c2` → `tr11c2/data/measure.md` (manifests `data/manifest*.json`).
- **Checks:** `python3 harness.py check tr11c2 b` in the scratch copy `tr11c2/co/b` (base `6c6fd08` plus the backed-up diff); output in `data/check-b*.{txt,log}`. The worktree was never touched. `breaks` were skipped on purpose.
- **LLM judge:** inputs in `tr11c2/neon-judge/`: the task text is byte-identical to TR7's judging; the diff excludes `current-task/` and `docs/`, with `-tr11c2b` masked; the mapping is in `mapping.json`. The judge's header says `Judge: gemini` without a version. The user ran it as Gemini 4 Neon (Medium) in Antigravity.
- **Limits:**
  - One run of a stochastic pipeline.
  - Costs are list-price equivalents.
  - Active time includes tool runtime while `tr11c3` ran in parallel.
  - The TR7 numbers come from an older harness, and TR7's phase costs include the parent's share.
  - The judge drifted +0.5 on the baseline's diff.
  - Breaks were not run.
