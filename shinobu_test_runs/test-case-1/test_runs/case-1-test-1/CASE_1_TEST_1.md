# First case report: Shinobu vs a direct session on jung 2.13 `patient-list-sort`

Date: 2026-12-07. This was Shinobu's first full run on a real project, with `loop.py run`, `scenarios.v3` and the fewer-stops rules all live. On the same day, the same task was built again in a plain Claude Code session. That duplication was an accident, but it gave a controlled comparison: same task, same repository, same model (`claude-sonnet-5-5`).

**Human verdict (2026-12-07): the first test run is a fail.** Shinobu's result is worse on both backend and UI. It was about 10× slower in active time and 16× more expensive, and it stopped to ask the user again and again. This report sets out the evidence and the causes.

The task (jung `docs/TASKS_02.md` 2.13): *"the patient list gets a switch between two orders: by name and by last session received. Default is last session received, most recent at the top. Patients are currently listed by `id`."*

---

## 1. Summary

| | A: direct session | B: Shinobu pipeline |
|---|---|---|
| Result | On jung `main`, pushed 17 min after the prompt | Stuck: sync blocked, then merge conflicts with A |
| Active time | **3.7 min** | **≈36 min** (9.7×) |
| Cost (API list prices) | **$0.64** | **$10.27** (16×) |
| API calls / transcripts | 32 / 1 | 390 / 62 |
| Questions put to the user | 0 | 8, in 6 prompts (2 more prompts at the conflict) |
| User messages needed | 5 | 7, plus a side session to change jung's test scripts |
| Rework loops | 1 (task tests added on request) | 4 |
| Feature code | +66 −11 | +52 −4, plus an API-order change for every caller |
| Tests | 8 cases, +222 lines | 9 cases, +488 lines |
| Accessibility | One toggle button whose label shows the current order | radiogroup with no arrow-key support; the lint error is suppressed |
| LLM judge — Code Quality (1–5) | **5.0** | 2.5 |
| LLM judge — Readability (1–5) | **4.5** | 3.5 |
| LLM judge — Overall (1–5) | **4.8** | 3.0 |

Where B is better, for balance:
- the selected option is visibly highlighted;
- its scenarios run against the real backend and cover more edge cases;
- **on today's schema (no index on `sessions.patient_id`) its query scales and A's does not.** That last point is A's one real defect, and it is fixed by adding an index (§3.1).

The pipeline did not lose because Sonnet wrote worse code inside it: every agent in both runs was the same model. **It lost through its structure.** Each scenario was built with the smallest possible change, and nothing in the pipeline ever stepped back to design the feature. Tests checked a stand-in for what the user sees instead of what the user sees. Lint was left until commit. Stops fired whenever a full-suite run was noisy. Status bookkeeping cost about as much as building a whole scenario. And nothing checked that the task was still open. §5 covers each cause.

---

## 2. The two runs

| | A | B |
|---|---|---|
| Brief | "do task 2.13 on main, no worktree, just add a button to change from name to session date" | "Shinobu, do task 2.13 … go ahead if no questions until gherkin scenarios, if not ask questions but all permitted" |
| Sessions | Claude Code `c310168b-e102-4321-9587-408fb269967b` (`~/.claude/projects/-home-castlemill-repositories-nicki/`) | Parents `35daff73-ce29-43e3-adf0-0a56dc459585` and `bc96608c-5bac-485e-9a3b-8649ddbbd654` (`~/.claude/projects/-home-castlemill-repositories-shinobu/`). Their subagents: 10 Shinobu runs and 32 sheep. Plus 18 sheep run by `loop.py` as separate `claude` processes (matching in §8). |
| Code | `0937846` (feature + unit tests) and `871fab5` (task tests), on jung `main` | `5e71dc2` on `feature/patient-list-sort` (base `94e55df`), not pushed. The worktree is paused mid-merge with conflicts in 3 files. |
| Shinobu rules in force | – | Spec and scenarios v2 at 00:46 UTC, before the day's changes. The build ran from 16:15 UTC, after `scenarios.v3` (`069c3af`), `loop-runner` and **fewer-stops** (`b749e50`, merged 12:34 UTC) had all landed. So this was the first real-project run of all three. |
| Timeline (UTC) | 12:31 → 12:48 | 00:46–00:52 spec/scenarios · 15 h idle · 16:04–16:49 rework, loop, refactors, review ×2 · 17:06–17:08 sync, blocked · 4 h stalled on the usage limit · 21:03–21:11 sync retry, then conflicts |

The task was already **Done on `main` at 12:34 UTC** (A's commit marks it Done in TASKS_02.md). That was more than 3.5 hours before B's build started. Nobody re-checked it: not the user's 16:04 question to Shinobu, not Shinobu, and no sheep. The duplicate only came to light at the merge.

---

## 3. Quality

### 3.1 Backend

| | A | B |
|---|---|---|
| Change | `listPatients` adds `last_session_date` to each patient (a correlated `MAX(session_date)` subquery over live sessions); the API order stays `ORDER BY id`. A new `PatientListItem` type. | `listPatients` runs a second query (`GROUP BY patient_id`) and **sorts the API response** by last session, ties by name. |
| Contract | The API gains one field; every caller is unaffected. | **Every `GET /api/patients` caller gets a new order.** The Inbox picker broke, and a later scenario patched it by re-sorting in `Inbox.tsx`: a fix for a side effect the change had created. |
| Consistency | One comparator (`localeCompare`, `sensitivity: "base"`) in the UI for both orders | Name order compares with `sensitivity: "base"` in the UI, but last-session ties use plain `localeCompare` in the server, so tie order follows case and accents. |
| Where the rule lives | All in the UI's `sortPatients()` | Split: one order on the server, the other in the component |
| How it got there | A deliberate design | Green #1's own return (the first green sheep): *"The order changed in the backend for every caller … I didn't run any other tests."* It also justified sorting in code because names are encrypted, which is true but beside the point: A computes the date in SQL and sorts in the UI. |

**Performance.** I re-measured both in in-memory SQLite (better-sqlite3 12.11.1, jung's schema including the `transcript` column):
- Each figure is the median of 15 runs, 3 for the slowest case.
- Both return identical dates (0 mismatches).
- Scripts: `/tmp/claude-1000/s/036919994057/scratchpad/bench/`.

| Patients / sessions (transcript size) | A, no index | B, no index | A, index `sessions(patient_id, session_date)` | B, index |
|---|---:|---:|---:|---:|
| 100 / 3,000 (2 KB) | 105 ms | 2.5 ms | 0.3 ms | 4.2 ms |
| 500 / 20,000 (2 KB) | 1,972 ms | 10 ms | 0.7 ms | 13 ms |
| 2,000 / 100,000 (200 B) | 14,852 ms | 35 ms | 8.0 ms | 64 ms |
| 2,000 / 100,000 (2 KB) | 31,169 ms | 42 ms | 4.6 ms | 69 ms |

A's subquery scans the sessions table once per patient. Jung has no index on `sessions.patient_id`, so **A as merged is the slow one today**: 0.1 s per list load at one therapist's scale, growing with history. With the index, A is the fastest of the four, about 10× faster than B. B gains nothing from the index, because it still has to read rows to check `deleted_at`.

**Verdict:** B's backend design is worse: it changes the contract, needs a compensating patch, and splits the sort rule. A's design is better but needs a one-line index to perform. Neither run added that index.

### 3.2 UI

| | A | B |
|---|---|---|
| Control | One `<Button variant="secondary">` whose label shows the current order, "Sort: last session" / "Sort: name"; a click toggles it. Placed next to "+ Add patient". | `role="radiogroup"` with two `<button role="radio" aria-checked>`, "by name" / "by last session received", in a new row under the search bar. |
| Visible state | Label text only; no `aria-pressed` | Highlighted option (`bg-olive-dark`), added **only after review 1 rejected** the first version, which looked the same either way |
| Keyboard / ARIA | Plain button; works by keyboard | It claims radio semantics but has no arrow-key navigation or roving tabindex, so each option is its own Tab stop. |
| Lint | clean | `useSemanticElements` failed the pre-commit hook at sync. The fix was `// biome-ignore lint/a11y/useSemanticElements` (option 2 of 4 offered), not native `<input type="radio">`. |
| Built how | In one edit, as a whole | Scenario by scenario. Green #1 left *"The switch does nothing yet … no click handler, because the test only checks the default state."* Click handling came in green #2, visible styling in the 9th scenario. |
| Code | `sortPatients()` with a doc comment, typed `PatientSort`, applied before `filterPatients()` | Inline sort in `useMemo` plus a `SORT_OPTIONS` table |

**Verdict:** B's control looks closer to a "switch". But it is an ARIA pattern only half implemented, the lint error is suppressed rather than fixed, and it took a review round trip to become visibly usable. A's is simpler and complete, but its state shows only in the label text.

### 3.3 Tests

| | A | B |
|---|---|---|
| Cases | 4 task cases (`tests/`) + 3 UI unit + 1 db unit | 9 task cases |
| Size | +222 lines | +488 lines |
| Style | `describe("Given …") / it("when …, then …")`, jung's existing convention | Shinobu v3 `cases` array. Case 1 is one 140-word sentence with 6 Givens. |
| Level | Backend through `app.request`; UI with stubbed fetch | UI against the real backend (`fetch` routed to `app.request`), plus Inbox |
| Coverage | latest live date or null, deleted excluded, default order, ties, no-session last, toggle both ways, case-insensitive, search keeps order | all of A's, plus statuses, tombstones, accents, reset on return/reload, kept after create/edit, Inbox unchanged, visible selection |
| Pass on own commit | 4/4 task (257 ms) · ui 48/48 · db 22/22 | 9/9 task (498 ms) · ui 45/45 · db 21/21 |
| Gaps | Task tests came only when the user asked ("Do you added tests?") | Scenario 1 said "visibly selected", but its test read `aria-checked`, so it passed on an invisible control. Review caught that, not the test. |
| Run against the other build | 4/4 fail on B's code | 8/9 fail on A's code |

The swapped runs fail mostly on selectors and API shape ("by name" radio vs "Sort: …" button; `last_session_date` field vs server order). Each suite is tied to its own implementation, so B's larger suite does not count as an independent spec.

### 3.4 Correctness against the task text

Both builds meet the task.
- A reached, by its own defaults, the decisions B's spec asked the user about:
  - `session_date`;
  - no persistence;
  - patients with no sessions at the bottom.
- The user's answers to B's three spec questions matched those defaults exactly.

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11

| Dimension | A: direct session | B: Shinobu pipeline |
|---|---:|---:|
| Architecture & Fit (1–5) | 5 | 2 |
| Correctness & Robustness (1–5) | 5 | 3 |
| **Code Quality (avg)** | **5.0** | **2.5** |
| Clarity & Simplicity (1–5) | 5 | 4 |
| Test Clarity & Maintainability (1–5) | 4 | 3 |
| **Readability (avg)** | **4.5** | **3.5** |
| **Overall (avg)** | **4.8** | **3.0** |

**Reasoning & evidence:**
- **A: direct session:**
  - *Architecture & Fit (5):* Preserves the existing `ORDER BY id` contract of `listPatients` in `backend/src/db/db.ts` (lines 56–73) while adding `last_session_date: string | null` via `PatientListItem extends Patient` (mirrored in `ui/src/types.ts`, lines 395–398), so other callers need zero compensating edits. Presentation sorting lives cleanly in `ui/src/pages/PatientList.tsx` (`sortPatients`, lines 313–327) and reuses the existing `Button` component (lines 374–382).
  - *Correctness & Robustness (5):* The correlated subquery in `backend/src/db/db.ts` (lines 62–66) filters `sessions.patient_id = patients.id AND deleted_at IS NULL`, safely ignoring both soft-deleted sessions and unassigned Inbox sessions (`patient_id IS NULL`). `sortPatients` in `ui/src/pages/PatientList.tsx` (lines 313–327) handles `null` dates (`?? ""` sorting last), breaks ties with case- and accent-insensitive `localeCompare(..., { sensitivity: "base" })`, and composes cleanly with `filterPatients` and editing-row preservation (`visiblePatients`, lines 356–366).
  - *Clarity & Simplicity (5):* Very concise, flat control flow, and crisp naming (`PatientListItem`, `PatientSort`, `sortPatients`, `last_session_date`). Every production change is immediately clear on first read.
  - *Test Clarity & Maintainability (4):* Individual tests in `backend/src/db/db.test.ts` (lines 9–37), `ui/src/pages/PatientList.test.tsx` (lines 238–294), and `tests/patient-list-sort.test.tsx` (lines 94–228) are short, spec-like, and assert real behavior without sleeps. Docked 1 point because the three UI sort tests in `tests/patient-list-sort.test.tsx` (lines 182–228) duplicate the three tests in `ui/src/pages/PatientList.test.tsx` (lines 252–294) nearly verbatim, and `tests/patient-list-sort.test.tsx` calls `vi.stubGlobal("fetch", ...)` (line 167) without unstubbing globals in `afterEach`.
- **B: Shinobu pipeline:**
  - *Architecture & Fit (2):* Changes `listPatients` in `backend/src/db/db.ts` (lines 5–23) to return patients in last-session order instead of `id` order, breaking the existing API ordering contract and requiring a compensating patch in `ui/src/pages/Inbox.tsx` (lines 529–532: `.sort((a, b) => a.id - b.id)`). Sorting responsibility is split awkwardly across backend (`"last"`) and frontend (`"name"` in `ui/src/pages/PatientList.tsx`, lines 562–567), and the sort switch uses raw `<button role="radio">` elements with a `biome-ignore lint/a11y/useSemanticElements` suppression (lines 584–602).
  - *Correctness & Robustness (3):* Main sorting flows, session-status/deleted/Inbox filtering (`WHERE patient_id IS NOT NULL AND deleted_at IS NULL`, `backend/src/db/db.ts` line 13), search grouping, and reload behavior work. However, tie-breaking in `backend/src/db/db.ts` (line 21) uses `a.name.localeCompare(b.name)` without `{ sensitivity: "base" }`, contradicting the case- and accent-insensitive `localeCompare(..., { sensitivity: "base" })` used in `ui/src/pages/PatientList.tsx` (line 565) for `"by name"` order. Additionally, the custom ARIA `radiogroup` in `PatientList.tsx` (lines 584–602) omits keyboard arrow-key navigation / roving `tabindex`.
  - *Clarity & Simplicity (4):* Production code is concise and easy to read (`db.ts`, `Inbox.tsx`, `PatientList.tsx`), with minor friction from having to trace both backend and frontend to see how the two orders work (`sortBy === "last"` relies implicitly on server order) and the inline lint suppression.
  - *Test Clarity & Maintainability (3):* `tests/patient-list-sort.test.tsx` exercises real end-to-end UI+backend behavior without sleeps and leaves existing test files untouched, but is overly verbose (488 lines) with ~165 lines of speculative probing helpers (`findOption` scanning 5 ARIA roles at lines 151–157; `isSelected` checking 4 attributes at lines 142–149), giant single-sentence Gherkin titles (lines 231, 293, 347, 478), a brittle `classList`/`style` JSON comparison (`selected-sort-option-visibly-distinct`, lines 485–512), and `vi.stubGlobal("fetch", ...)` without `vi.unstubAllGlobals()` cleanup.

---

## 4. Time, tokens and stops

### 4.1 Active time

**Method:**
- Turns are split at real user messages.
- Each turn runs from the user message to the last entry before the next user message.
- Every `AskUserQuestion` wait (tool_use → tool_result) is subtracted.
- Sheep run inside the parent's turn, so time is not double-counted.
- B's two parent files are merged and de-duplicated by uuid.

**Excluded:**
- A's unrelated navbar request;
- B's 16:50 side request;
- everything from B's 21:11 conflict onwards.

| Phase | A (min) | B (min) | B note |
|---|---:|---:|---|
| Spec + questions + scenarios | – | 3.3 | 2.8 min of user waits removed |
| Rework: scenarios v2 → v3 | – | 1.7 | Caused by Shinobu's own format change |
| Build | 2.0 | 9.8 | 8 red/green pairs as 16 `claude` processes |
| Commit + push | 0.3 | – | |
| Refactors + review 1 | – | 11.8 | 2 flaky-suite stops; 6.5 min of waits removed |
| Review rework (9th scenario, refactors, review 2) | – | 5.2 | |
| Task tests on request | 1.3 | – | |
| Sync | 0.1 | 4.2 | Lint block, then retry; 6.0 min of waits removed |
| **Total** | **3.7** | **≈36.0** | |

### 4.2 Tokens and cost

**Method:**
- Sum `message.usage`, de-duplicated by `message.id`.
- Sonnet 5.5 list prices: $2 per M input, $10 per M output, $0.10 per M cache read; cache writes $2.50 per M (5-minute) or $4 per M (1-hour).
- These are API-equivalent figures, not plan billing.

| | A | B | B/A |
|---|---:|---:|---:|
| Input | 72 | 814 | 11× |
| Output | 14,182 | 166,375 | 12× |
| Cache read | 1.98 M | 20.29 M | 10× |
| Cache write | 109 k | 2.16 M | 20× |
| **Cost** | **$0.64** | **$10.27** | **16×** |

**B by phase:**

| Phase | Cost |
|---|---:|
| Spec/scenarios | $1.44 |
| v2→v3 rework | $0.78 |
| Red/green loop | $3.11 |
| Refactors + review 1 | $1.76 |
| Review rework | $1.59 |
| Sync | $1.60 |

**B by role:**

| Role | Cost |
|---|---:|
| loop red | $1.87 |
| shinobu | $1.85 |
| parent | $1.40 |
| loop green | $1.29 |
| **status** | **$1.28 (12%)** |
| green-refactor | $0.51 |
| red-refactor | $0.46 |
| review | $0.42 |
| sync | $0.40 |
| scenarios | $0.35 |
| spec | $0.29 |
| start | $0.14 |

Each sheep starts cold and writes 20–50 k tokens of cache before doing anything. B had 62 of those starts; A had one.

**B sheep, wall time.** Each figure runs from the sheep's first to last timestamp, so nested agents overlap.

| Sheep | Count | Wall (min) |
|---|---:|---:|
| shinobu | 10 | 32.9 |
| loop red | 9 | 6.1 |
| loop green | 9 | 3.3 |
| green-refactor | 4 | 8.5 |
| red-refactor | 2 | 3.1 |
| review | 2 | 1.5 |
| scenarios | 3 | 1.1 |
| spec | 2 | 0.9 |
| sync | 2 | 0.9 |
| status | 16 | 2.2 |
| start | 1 | 0.3 |

### 4.3 Every stop in B

| # | UTC | Who stopped | Why | Within the rules? | Avoidable? |
|---|---|---|---|---|---|
| 1 | 00:48 | spec | 3 product questions (sort date, persistence, patients with no sessions) | Yes: the brief allowed questions, and fewer-stops wasn't in yet | Yes: the answers matched sensible defaults (A picked the same) |
| 2 | 16:04 | user | "Workflow changed; would this still work?" | – | Yes: caused by Shinobu's own format change |
| 3 | 16:13 | user | Approve redoing the scenarios in v3 | – | Yes, as #2 |
| 4 | 16:29 | green-refactor | `pnpm test:all` failed before any edit: `app-load.functional.test.ts` timed out (5 s) | Yes: refactors aren't covered by fewer-stops | Yes: one slow run under load |
| 5 | 16:33 | green-refactor | After the refactor, 3 unrelated tests timed out, running 5–6× slower; machine load ≈28 from the 2.12 pipeline running at the same time | Yes | Yes: a re-run settled it |
| 6 | 16:43 | review | Selected option not visible (blocking) | Yes | Yes: a test asserting what the user sees, at red, would have caught it |
| 7 | 16:49–17:06 | user | Spent 17 min having another session take `app-load` out of `test:all` (jung `94e55df`), cherry-picked into the worktree | – | It's a side cost of #4–#5 |
| 8 | 17:07 | Shinobu | Sync consent, warning that the tests changed after review | Yes: the one consent left | No |
| 9 | 17:08 | – | **Usage limit hit** (parent: "You've hit your monthly spend limit"); 4 h stall until "continue" at 21:03 | – | Partly: B spent 16× A's tokens |
| 10 | 21:04 | sync | Pre-commit Biome failed on `role="radio"` | Yes | Yes: no lint run before sync |
| 11 | 21:11 | sync | Merge conflicts: `main` already had 2.13 | Yes | Yes: nobody checked whether the task was still open |

That makes 10 interruptions for one small feature; 9 were avoidable. Fewer-stops removed the red/green stops that caused the 2.12 hours. All of this run's stops came from steps that rule does not cover: spec, refactors, review and sync.

---

## 5. Root causes

1. **No design step; building by smallest change per scenario.**
   - Green's job is "the smallest implementation change that passes" one case. Scenario 1 needed a default order, and the smallest change was to sort `/api/patients` on the server. That choice changed the contract for every caller. Scenario 8 then had to patch the Inbox to undo the side effect.
   - The UI was built the same way: a switch with no handler (#1), then a handler (#2), then styling (9th scenario).
   - The refactor sheep are limited to tidying within each file's domain, and they never revisit the architecture.
   - A, by contrast, designed the whole feature in one pass: data in the API, policy in the UI.
2. **Tests check a stand-in for what the user sees.**
   - Red turned "visibly selected" into an `aria-checked` check. It passed on an invisible control, and only review caught the gap.
   - Scenario-level tests are only as good as red's translation, and nothing checks that translation before green builds against it.
3. **Lint is not in the loop.** Green and both refactors run tests only. Biome first ran in the pre-commit hook at sync, the last step. By then the only cheap way out was a suppression.
4. **Gating on the full suite in a shared, noisy environment.**
   - Each refactor runs `pnpm test:all` before and after editing. That suite holds tests unrelated to the task, including a 5 s app-load test.
   - At load average ≈28, with the 2.12 pipeline running at the same time, single-run timeouts turned into stops. A re-run, or a scoped suite, would have avoided two questions and the side session.
5. **Bookkeeping that costs as much as building.**
   - 16 `sheep-status` spawns cost $1.28. That's 12% of the run, about the same as all 9 green steps ($1.29).
   - 10 Shinobu re-spawns cost $1.85.
   - Every cold start pays 20–50 k tokens of cache writes.
6. **Changing the format mid-task.** The v2→v3 change (`069c3af`, 12:15 UTC) invalidated a task already in flight, costing 2 user turns and $0.78. There was no migration; the scenarios were rewritten.
7. **No check that the task is still open.** `sheep-start` pulled `main` at 00:46. Over the next 20 hours, nothing re-checked `main` or TASKS_02.md, not even when the user asked at 16:04 whether to carry on. The whole run duplicated work already shipped.
8. **Stops remain wherever fewer-stops does not reach.** Fewer-stops covers red/green. Spec questions, the refactors' "suite not green" rule, review's blocking findings and sync's hook failures are all still stops, each one an extra Shinobu round trip.

---

## 6. What the direct session did that the pipeline could not

- **It read the code and designed the feature before editing:** API field, UI comparator, placement next to existing buttons.
- **It took product defaults instead of asking,** and stated them in its summary. They matched the user's later answers to B.
- **It ran typecheck, biome and the affected suites before committing.** Its one hook failure (formatting) it fixed on its own.
- **One context, one cold start, no status files.**
- **Its one gap was task tests in jung's `tests/` convention,** added on request in 1.3 min. Its other gap, the missing index, is real; the pipeline missed it too.

---

## 7. Follow-ups (proposals; not decided)

These are candidates for discussion, ranked by how much of this run they would have saved.

1. **A design step before the first red.** A short plan (where data lives, what changes in the API contract, which callers are affected) that green builds toward, instead of the smallest change per case. *(Root causes 1, 2.)*
2. **Check that the task is still open, at start and before sync:** re-read the task source on `main`, and stop if it's already Done. *(7)*
3. **Run lint and typecheck inside green and the refactors,** not just at the commit hook. *(3)*
4. **Scope the refactors' gate and tolerate flakes:** run the task's tests plus the affected packages, and re-run once before declaring the suite red. Running `test:all` belongs to review only. *(4)*
5. **Fold status updates into `loop.py` / Shinobu** as a script call, not a sheep spawn. *(5)*
6. **Extend fewer-stops to spec (take defaults and note them), refactors and review (fix non-blocking findings in-loop).** *(8)*
7. **When a format changes, migrate existing tasks** instead of making them redo the step. *(6)*
8. **Re-run this comparison on the next small task** before building more pipeline.

---

## 8. Method and sources

- **Transcripts:**
  - **A:** `c310168b-….jsonl`.
  - **B parents:** `35daff73-…` and `bc96608c-…` (the second re-contains 40 of the first's messages, so everything is de-duplicated).
  - **B subagents:** 35 + 7 in their `subagents/` dirs, with `.meta.json` giving `agentType`.
- **How `loop.py` sheep were matched.** They are top-level transcripts in `~/.claude/projects/-home-castlemill-repositories-shinobu/` that meet three checks:
  - `cwd` is `worktrees/project-jung-patient-list-sort`;
  - the first prompt is the `# Sheep red` / `# Sheep green` skill body;
  - timestamps fall inside Shinobu run `a5d486e0` (16:15–16:25, 16 processes) or `a421ba2d` (16:44, 2 processes).

  Sheep running in `project-jung-analysis-queue-new` at 16:34–16:44 belong to task 2.12 and are excluded.
- **Code:** read with `git show` / `git diff` only. The mid-merge worktree was not touched. Tests, lint and typecheck ran in throwaway `git worktree add --detach` copies of `871fab5` and `5e71dc2`, since removed.
- **Unrelated changes:** none in either diff. Diffing A against B's base (`94e55df`) shows README, package.json and vitest config changes, but those belong to `94e55df` (the app-load script change, on the feature branch only), not to A.
- **Diff counts (`git diff --numstat`):**
  - **A** (`9e7f6d9..871fab5`): +289 −12, 7 files.
  - **B** (`94e55df..5e71dc2`): +540 −4, 4 files.
- **Limits:**
  - Active time includes tool runtime, so B's phase 4 is inflated by load from the 2.12 pipeline.
  - A's brief was simpler ("just add a button"), while B was invited to ask questions.
  - Costs are list-price equivalents.
  - One task is one data point.
- **Scripts:** session scratchpad `/tmp/claude-1000/s/036919994057/scratchpad/` (`scan.py`, `turns.py`, `phases.py`, `bench/`). It isn't durable; the method above is enough to reproduce.
- **LLM judge (retroactive, 2026-12-11):** scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Diffs (`9e7f6d9..871fab5` and `94e55df..5e71dc2`) were extracted read-only, anonymized, and randomized (`Candidate 1` = A direct, `Candidate 2` = B Shinobu 1.0); raw outputs saved under `~/repositories/shinobu-test-runs/retro-judge/outputs/`.
