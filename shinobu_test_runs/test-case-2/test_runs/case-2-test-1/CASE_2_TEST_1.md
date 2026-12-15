# Seventh case report: Test Run 7, Direct vs Shinobu A (merged) vs Shinobu B (split) on jung 5.2 `fiscal-profile-and-recipient-fields`

Date: 2026-12-11, 18:59 → 19:30 UTC (runs), measured the same evening. The same task was built three times, one after the other, from the same base commit (`44c1498` on `tr7/base`, a private origin without the finished 5.2), with the same model (`claude-sonnet-5-5`, medium effort, bypass permissions) and the same settled spec (`~/repositories/shinobu-test-runs/tr7/5.2-spec.md`): once in a plain session (**Direct**), once by Shinobu with one build sheep (**A**), and once by Shinobu with separate red, green and refactor sheep (**B**). Shinobu ran on the uncommitted rules at `ef8bda5` (copied to `tr7/rules.txt`). The finished commit `20d37a6` (built by another model from an earlier brief) serves as a quality reference.

**Human verdict (2026-12-11):** *"It's an improvement for sure. Also, cost is now 'only' the double"*, compared with Test Run 1, where Shinobu cost 16× Direct ($10.27 against $0.64) and took 9.7× the active time. **Headline:** all three builds are correct and nearly identical in design: every requirement met, 12 of 12 probes passed, suites green. **A cost 1.44× Direct and B 2.48×.** Both ratios are lower than on the queue task (about 2× and 3×), but neither moved enough to count as a clear change. The quality differences are small and sit in the tests: each run's suite caught 14 of 15 deliberate breaks, and each missed a different one. Direct's miss matters most: old sessions' partner following the patient's current partner, the core of the snapshot.

The task: the settled spec, `5.2-spec.md`, §1–§4 (therapist table, patient and partner billing fields, IRPF and billing direction, `sessions.referral_partner_id` snapshot, API, UI, tests).

---

## 1. Summary

| | Direct | A (merged) | B (split) | Reference `20d37a6` |
|---|---|---|---|---|
| Result | committed `98fe159` in its own clone | `review: pass`, uncommitted | `review: pass`, uncommitted | committed |
| **Cost** (list price) | **$1.20** | **$1.73** (1.44×) | **$2.97** (2.48×) | – |
| **Active = wall time** | **5.0 min** | **6.8 min** (1.4×) | **14.4 min** (2.9×) | – |
| Tokens, all kinds | 3.94 M | 5.74 M | 9.86 M | – |
| Output tokens | 32,799 | 44,823 | 82,843 | – |
| API calls / transcripts | 32 / 1 | 65 / 4 | 119 / 8 | – |
| Sheep | 0 | 3 (plan, build, review) | 7 (plan, red ×2, green ×2, refactor, review) | – |
| Stops / questions / nudges | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | – |
| Rework loops | – | 0 | 1 green→red handback ($0.28, 2.4 min) | – |
| Review rounds | – | 1 | 1 | – |
| Scenarios | – | 6 | 9 (8 from plan, S9 added by red) | – |
| Feature code | +657 −24, 12 files | +534 −28, 11 files | +501 −26, 11 files | +811 −47, 12 files |
| Tests and helpers | +725 −1, 7 files; 18 new cases | +607 −0, 4 files; 6 new cases | +1,119 −11, 4 files; 9 new cases | +1,169 −4, 6 files; 15 new cases |
| `test:all` ×2 · `check` · `typecheck` | green ×2 · clean · clean | green ×2 · clean · clean | green ×2 · clean · clean | green ×2 · clean · clean |
| Checklist (23 scored) | 23 | 23 | 23 | 23 |
| Probes (12 scored) | 12 | 12 | 12 | 12 |
| Deliberate breaks caught (of 15) | 14 (missed M14) | 14 (missed M10) | 14 (missed M6) | 14 (missed M7) |
| Contamination | none | none | none | – |
| LLM judge — Code Quality (1–5) | **4.5** | **4.5** | 3.0 | **4.5** |
| LLM judge — Readability (1–5) | **4.5** | **4.5** | 3.0 | 4.0 |
| LLM judge — Overall (1–5) | **4.5** | **4.5** | 3.0 | 4.3 |

Where Direct is better, for balance: cheapest and fastest; a separate `TherapistDetailsCard` component instead of 100+ lines inside the page; the most test cases (18), at three levels. Where A and B are better: their tests drive the real pages against the real backend in one task file, the project's convention; B's review found the one real defect (bad body wipes the therapist row). See §3 and §5.

### Answers to the handoff's six questions

1. **Does Shinobu meet the bar (no dearer than Direct, at least as good)?** **A: no**, on cost only. It was 1.44× Direct and at least as good: same checklist, probes and break score, tests in the project's convention, written test-first and reviewed. **B: no**, at 2.48× Direct with the same quality.
2. **Does the extra cost shrink on a bigger task?** **No clear change.** B is 2.48× (queue task: about 3×; "clear" would have needed ≤ 2× or ≥ 4×). A is 1.44× (about 2×; needed ≤ 1.3× or ≥ 2.7×). Both moved down. Shinobu's absolute cost hardly moved (A $1.85 → $1.73, B $2.88 → $2.97) while Direct went from $0.95 to $1.20 for about 3× the code. So the overhead looks mostly fixed, but one run each can't show that.
3. **Which has the best quality?** **A near tie.** All score 23/23 on the checklist, 12/12 on the probes and 14/15 on the breaks, and all pass every suite, as does the reference. Direct: best UI structure, but its tests leave the snapshot's history unguarded (M14). A: cleanest backend, fewest tests, partner edit untested (M10). B: the most thorough tests, and the only review that found the real defect, but it carries an unasked migration change and a third copy of a helper. All three share the bad-body defect the reference doesn't have.
4. **Is red fast when few old tests break?** **Faster.** First red took **241 s** (queue: 352–520 s), $0.87, 33,939 output tokens, and wrote a 986-line, 9-case file. It changed **no** old test file; after the handback, 2 old files had lines changed or removed (`TherapistProfile.functional` +35 −8, `db.test.ts` +1), and green changed `fakeApi` (+97 −3). **The handback did not disappear**, but shrank to **$0.28** (red again $0.17 + green again $0.11; previously $0.30–0.60). Its cause was new: a UI name clash, not old tests needing updates (§5.2).
5. **Does B cope with the larger size in one pass?** **Yes:** one review round, no requirement missed, 14 of 15 breaks caught. There were 9 scenarios, one over the cap of 8, because red appended S9 for the `fakeApi` requirement (its rule allows that).
6. **Which rules were ignored or unclear?**
   - **Review read `spec.md` (Design included) and `log.md` first:** both reviews, against `review-execution/SKILL.md:14`. Ignored.
   - **A's build skipped refactor:** it said so itself. Ignored.
   - **A's build skipping test-first:** not this time. Tests were written and run before the implementation.
   - **Shinobu shortening log lines:** not this time. Every `log.md` line that came from a `Result:` line matches it word for word. B's plan sheep (and A's refactor-less build) gave none or a bare one, so Shinobu wrote B's `plan: done` itself, as its final message says.
   - **Green calling a failure "already there":** not this time. The one lint warning green called pre-existing really is on the base.
   - **Refactor changing little:** again. B's refactor merged two migration loops and left the tests alone, for $0.23.
   - **Unclear:** the scenario cap versus red's "append a scenario" rule. They conflict when plan already wrote 8.

## 2. The runs

| | Direct | A | B |
|---|---|---|---|
| Brief | the handoff's Direct prompt, verbatim | `shinobu start jung-tr7-a 5.2 fiscal-profile-tr7a merged` + the handoff's lines | `shinobu start jung-tr7-b 5.2 fiscal-profile-tr7b` + the handoff's lines |
| Session | `local_94d82c1d…`, transcript `947b51db-1223-4a4a-a150-0164884d5d5c` (in `-home-castlemill-repositories-jung-tr7-direct`) | `local_1e434a88…`, transcript `6b694ae6-c846-471a-a78b-74499c9c6473`, 3 subagents | `local_533f128f…`, transcript `47ca0d8a-7c9e-4b97-8f72-623c14ac5897`, 7 subagents |
| Code | `~/repositories/jung-tr7-direct`, commit `98fe159` | `worktrees/jung-tr7-a-fiscal-profile-tr7a`, uncommitted | `worktrees/jung-tr7-b-fiscal-profile-tr7b`, uncommitted |
| Timeline (UTC) | 18:59:52 start · 19:00:35 feature code · 19:02:42 tests · 19:04:41 commit, done | 19:07:06 start · 19:07:16 plan (0.7 min) · 19:08:02 build (4.7 min) · 19:12:49 review (0.9 min) · 19:13:56 done | 19:15:07 start · plan 19:15:15 (1.0) · red 19:16:20 (4.0) · green 19:20:25 (4.1) · red again 19:24:36 (1.2) · green again 19:25:53 (1.0) · refactor 19:26:57 (1.4) · review 19:28:26 (0.9) · 19:29:32 done |

The first start of Direct was refused because the app's folder-trust prompt went unanswered; it started on the second try after the user replied. No run needed a nudge, and none timed out. The runs did not overlap.

## 3. Quality

### 3.1 Backend

All three made the same design, close to the reference and to the spec, which names every column: a single-row `therapist` table (`CHECK (id = 1)`) with an upsert; patient and partner columns added with the `PRAGMA` + `ALTER TABLE` pattern; every new text field encrypted on create and on update; `irpf_percentage` and `billing_direction` with the spec's CHECKs and defaults; `referral_partner_id` added to `getPatientFeeSnapshot()`, written on upload, Inbox assign and first-origin backfill, and cleared in `deleteSession()`; `GET`/`PUT /api/therapist` with blank → null and `phoneFormatError`.

| | Direct | A | B |
|---|---|---|---|
| Parser reuse | own blank-to-null loop in the route; partner parser keeps its own `optionalText` | exports `optionalText` from `patient-input.ts`, reuses it in partner parser and route (tidiest) | a third copy of `optionalText` in the route (review flagged it as a nit) |
| Out-of-scope change | none | none | `migrateSessionsToSyncSchema` now tolerates a sessions table without `results_json`/`error_message`. Harmless, but made only so red's very old schema fixture in S7 could migrate. |
| Stale doc comment on `deleteReferralPartner` | left | left (review flagged it, unfixed) | fixed |
| **PUT with a non-object or invalid JSON body** | saves an all-null row, wiping the details | same | same (review flagged it as minor, unfixed) |

The last row is the only defect found. Checked by request (`tr7/probes/bad-body.mts`): after a first save, `PUT` with `not json`, `[1,2]`, `42` or `null` returns 200 and erases the name in all three runs, and 400 with nothing changed in the reference.

**Why the reference is right and the runs are not:** the base has two parser styles. `parseNewPatient` refuses a non-object with *"A JSON object body is required"* (`patient-input.ts:101`). `parseReferralPartner` silently turns a non-object into `{}` (`referral-partner-input.ts:28`), which is harmless there only because `name` is then required and missing, so the request fails anyway. The reference's new `therapist-input.ts` copies the patient style, with the same message. All three runs copied the partner style into a payload where every field is optional, so the `{}` becomes a valid "clear everything" save. The spec says nothing about malformed bodies, so nothing pushed any of them to check. The UI always sends an object, so it needs a broken or hand-made client to trigger, but it erases the details silently.

**Verdict:** equal correctness; A's backend is the cleanest, B's carries one unasked change.

### 3.2 UI

All three: three optional inputs in `PatientForm`, five partner fields with IRPF prefilled at 15 and the select "Partner collects & pays me" / "I collect from patients", the fiscal form on the Therapist Profile page next to the tabs, `types.ts`, an API client and `test/fakeApi.ts`. The UI code is almost line-for-line the same in `PatientForm` and `referralPartner.ts`.

| | Direct | A | B |
|---|---|---|---|
| Fiscal form | separate `TherapistDetailsCard.tsx` (196 lines), page +2 lines | inline `FiscalDetails` in `TherapistProfile.tsx` (+137) | inline in `TherapistProfile.tsx` (+102) |
| Button name | "Update details", chosen to dodge an old test's `/^Sav/` | "Update fiscal details", same reason | "Save", and the existing page tests were scoped to the tab panel instead |
| Partner list shows billing details | no | yes (one summary line) | no |

**Verdict:** equivalent behaviour. Direct's component split is the easiest to maintain; B fixed the clash in the tests rather than by renaming the button, which is cleaner for the user but cost a handback.

### 3.3 Tests

| | Direct | A | B |
|---|---|---|---|
| Where | 2 new backend files (`fiscal.test.ts`, `fiscal-route.test.ts`), a UI unit file, cases in 2 UI functional files | one task file `tests/fiscal-profile-tr7a.test.tsx`, 6 cases (572 lines) | one task file `tests/fiscal-profile-tr7b.test.tsx`, 9 cases (986 lines) |
| Level | DB, route and component (fake API); partner form only through its parser | real backend + real pages, in process | real backend + real pages; S9 on the fake API |
| Existing files changed | 4 (1 with a removed line: `PatientList.functional`); `fakeApi` +70 | 3, additions only (`db.test.ts` +1, `Inbox.test.tsx` +3, `fakeApi` +31) | 3, 2 with removed or changed lines (`TherapistProfile.functional` +35 −8, `fakeApi` +97 −3) |
| Test-first | no: feature code at 19:00:35, tests from 19:02:42 | yes: task file at 19:09:38, implementation from 19:10:09 | yes (red, then green) |
| Breaks caught | 14 of 15; missed **M14** (recorded partner follows the patient's current partner) | 14 of 15; missed **M10** (editing a partner ignores the five new fields) | 14 of 15; missed **M6** (a blank therapist field stored as `""` instead of unset) |

**Deliberate breaks** (`evaluator.md` §4; `tr7/probes/breaks.py`): 15 breaks, each made alone to each codebase, then that codebase's own `pnpm test:all`. Every pattern fitted all four codebases, so all 60 ran. Run four in parallel, six catches in A and B came only from two unrelated journey tests timing out under load (`App.test.tsx` "walks patient create…", a functional "create a patient, search, upload…"). Rerun one at a time, all six were caught by the task's own S1, S2 or S3, so they count. Every break was also checked with the probes: 14 of 15 make a probe fail. M10 makes none fail, because P6 sends only invalid partner values; it is real by construction (the UPDATE keeps the old values).

| Missed break | What it means |
|---|---|
| Direct: M14 | Its snapshot test sets the origin and deletes the partner, but never moves a patient to another partner and rereads old sessions. The behaviour the snapshot exists for is unguarded. |
| A: M10 | S3 creates a partner with the new fields but never edits one through `PUT`. |
| B: M6 | S1's "fields left blank → saved as empty, shown empty" checks the form shows empty, not that the API returns null. |
| Reference: M7 | Its tests create partners with explicit IRPF values only. |

A's M6 was caught only by old patient tests, because A's therapist route reuses the patients' `optionalText`. Direct's catches all came from its backend unit and route tests. A's and B's came from their task files, except where noted.

### 3.4 Correctness against the spec

The evaluator checklist (`../../evaluator.md` §2, judged against `5.2-spec.md` where they differ), C1–C24 without C21, scored on the probes, the migration probe and the code: **every item met by all three and by the reference.** Noted, not scored: C21 (deleting a session clears the partner) is met by all three (`deleteSession` sets `referral_partner_id = NULL`); C25 (patient creation stays quick) holds, as the fields are optional and P11 creates a patient with none.

The spec's own points: a migration on an existing database (P7/P9: a database built by the base code opens without error in all three; partners get 15 and `partner_collects`; old sessions keep fee and percentage with no partner; `foreign_key_check` empty); encryption of every new text field (P3: no stored value appears in plain text in any table, after create and after patch); foreign tax IDs accepted (P4: `X900001`).

Probes (`tr7/probes/zz-probe.test.tsx`): P1–P4, P6, P8, P10–P12 in one task-harness file, P7/P9 as two scripts (`build-old.mts` on the base, `read-new.mts` on each arm), P13 as the base's own billing tests in `test:all`. Calibrated on `20d37a6` (all pass) and on the base (all fail, each for a real reason: missing labels, 404, missing columns). No mapping step was needed: the spec fixed `/api/therapist` and every field name, and all three used them. P5 and P14 were not run.

### 3.5 Code quality & readability (LLM judge)

Judge: `Gemini 4 Neon (Medium)` · Rubric: `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`) · Blind: yes · Scored retroactively on 2026-12-11

| Dimension | Direct | A (merged) | B (split) | Reference `20d37a6` |
|---|---:|---:|---:|---:|
| Architecture & Fit (1–5) | 5 | 5 | 3 | 4 |
| Correctness & Robustness (1–5) | 4 | 4 | 3 | 5 |
| **Code Quality (avg)** | **4.5** | **4.5** | **3.0** | **4.5** |
| Clarity & Simplicity (1–5) | 5 | 5 | 4 | 4 |
| Test Clarity & Maintainability (1–5) | 4 | 4 | 2 | 4 |
| **Readability (avg)** | **4.5** | **4.5** | **3.0** | **4.0** |
| **Overall (avg)** | **4.5** | **4.5** | **3.0** | **4.3** |

**Reasoning & evidence:**
- **Direct:**
  - *Architecture & Fit (5):* Idiomatic fit everywhere: `therapist` table with `CHECK (id = 1)` and `ON CONFLICT(id) DO UPDATE`, `migrateReferralPartnersBilling` helper in `backend/src/db/db.ts`, focused `backend/src/routes/therapist-details-route.ts`, and a dedicated `ui/src/components/TherapistDetailsCard.tsx` keeping `ui/src/pages/TherapistProfile.tsx` to a 2-line change. Zero out-of-scope churn.
  - *Correctness & Robustness (4):* Schema constraints, encryption at rest, `getPatientFeeSnapshot`, first-time backfill in `updatePatient`, and tombstone clearing in `deleteSession` are all sound. One robustness gap: `parseTherapistDetails` in `backend/src/routes/therapist-details-route.ts` falls back to `{}` when `body` is non-object/null (e.g., malformed JSON), silently wiping stored therapist details to `null` with `200 OK` instead of returning `400`.
  - *Clarity & Simplicity (5):* Concise, high signal-to-noise implementation across both backend and frontend. `TherapistDetailsCard.tsx` uses a clean `field` helper and `apply` callback; `ui/src/lib/referralPartner.ts` is crisp and readable.
  - *Test Clarity & Maintainability (4):* Clean, well-scoped test files (`backend/src/db/fiscal.test.ts`, `backend/src/routes/fiscal-route.test.ts`, `ui/src/lib/referralPartner.test.ts`, and Gherkin-style additions in `PatientList.functional.test.tsx` and `TherapistProfile.functional.test.tsx`) with minimal existing-test churn (1 line in `db.test.ts`). Minor blemishes: a redundant 3-line sanity test at the end of `fiscal.test.ts` (`encryptField("x") !== "x"`) and no UI functional test for `ReferralPartners`.
- **A (merged):**
  - *Architecture & Fit (5):* Cleanest reuse in the group: exports `optionalText` from `backend/src/routes/patient-input.ts` and reuses it in both `referral-partner-input.ts` and `therapist-route.ts` (zero helper duplication). `addReferralPartnerColumns` in `backend/src/db/db.ts` is table-driven; `FiscalDetails` in `ui/src/pages/TherapistProfile.tsx` reuses `<PhoneInput>` and names its submit button `"Update fiscal details"` (avoiding any churn in `TherapistProfile.functional.test.tsx`). Zero out-of-scope edits.
  - *Correctness & Robustness (4):* Encryption at rest, CHECK constraints, `SessionRow`, `getPatientFeeSnapshot`, `updatePatient` backfill, and `deleteSession` tombstone clearing are all sound. Same single robustness gap as Direct and B: `backend/src/routes/therapist-route.ts` treats malformed/non-object JSON bodies as `{}` and silently clears stored therapist fields with `200 OK` instead of returning `400`.
  - *Clarity & Simplicity (5):* The most concise diff overall with high signal-to-noise: clean `Record<string, string>` migration table, shared `optionalText`, straightforward `FiscalDetails` component, and clean `ReferralPartners.tsx` list display of fiscal fields.
  - *Test Clarity & Maintainability (4):* `tests/fiscal-profile-tr7a.test.tsx` is a focused 572-line suite of 6 Gherkin-style behavioral tests (`S1`–`S6`) with minimal edits to existing tests (`db.test.ts` +1 line, `Inbox.test.tsx` +3 lines for required `Patient` fields). Minor test hygiene blemishes: an unused `type` helper function, an uncleaned `mkdtempSync` temp directory in `S6`, and `S1` typing `"+34 600 111 222"` into the number input of `<PhoneInput>`.
- **B (split):**
  - *Architecture & Fit (3):* Backend routing (`backend/src/routes/therapist-route.ts`) and migrations (`BILLING_COLUMNS`) are tidy, but `ui/src/pages/TherapistProfile.tsx` (`FiscalDetails`) renders `phone` as a plain `<input type="text">` instead of reusing `<PhoneInput>`, uses a colliding `"Save"` button label that forces 7 edits in `TherapistProfile.functional.test.tsx`, omits `referral_partner_id` from `SessionRow` in `backend/src/db/db.ts`, places `getTherapist`/`saveTherapist` after `export const db = openDb()`, and alters `seedPatient`'s default `phone` in `test/fakeApi.ts` from `null` to `"+34 600 000 000"` as a compensating patch for its own test.
  - *Correctness & Robustness (3):* Same malformed-JSON silent-wipe bug in `backend/src/routes/therapist-route.ts` (`input = ... : {}`). Additionally, `SessionRow` is missing `referral_partner_id`, `FiscalDetails` lacks `<PhoneInput>` and never displays save confirmation or refreshes `draft` with server-trimmed values, and `parseReferralPartnerDraft` in `ui/src/lib/referralPartner.ts` rejects blank IRPF instead of defaulting to `15`.
  - *Clarity & Simplicity (4):* Production code is concise and easy to read (`FiscalDetails` with `FISCAL_FIELDS`, compact `therapist-route.ts` and `db.ts`), with minor inconsistencies (missing placeholders on new `ReferralPartners.tsx` inputs and `FiscalDetails` inputs).
  - *Test Clarity & Maintainability (2):* Everything is packed into a single 986-line `tests/fiscal-profile-tr7b.test.tsx` that imports `../backend/node_modules/better-sqlite3` directly, nests sub-scenarios (`s1InvalidPhone`, `s2Blank`, `s3Bounds`, etc.) inside mega-`it` blocks, omits `DELETE FROM patients` in `beforeEach`, has a no-op `waitFor` in `S9` (`queryByRole("alert")` is already null before clicking Save), and introduces avoidable churn across 7 assertions in `TherapistProfile.functional.test.tsx`.
- **Reference `20d37a6`:**
  - *Architecture & Fit (4):* Follows repository patterns cleanly across `backend/src/db/db.ts` (PRAGMA migrations, `addSessionsColumn`, `getPatientFeeSnapshot`, `deleteSession`), `backend/src/routes/therapist-profile-route.ts` (`/api/therapist`), `PatientForm.tsx`, and `ReferralPartners.tsx`. Minor blemishes: duplicates `optionalText` in `backend/src/routes/therapist-input.ts`, and places the entire fiscal view/editor inline inside `ui/src/pages/TherapistProfile.tsx` (~150 added lines) rather than extracting a small component.
  - *Correctness & Robustness (5):* Solid throughout. `parseTherapist` in `backend/src/routes/therapist-input.ts` explicitly rejects non-object/malformed JSON bodies with `400`; `saveTherapist` uses a transaction; `updatePatient` backfills both `referral_percentage` and `referral_partner_id` on live sessions; `deleteSession` clears `referral_partner_id = NULL` on tombstone delete; all new text columns are encrypted at rest and null-safe.
  - *Clarity & Simplicity (4):* Backend modules and `PatientForm.tsx`/`ReferralPartners.tsx` are crisp and idiomatic, but `ui/src/pages/TherapistProfile.tsx` accumulates 8 new `useState` hooks and three repeated label/input blocks inline.
  - *Test Clarity & Maintainability (4):* Thorough behavioral coverage across `backend/src/db/db.test.ts`, `backend/src/routes/patients-route.test.ts`, `backend/src/routes/__tests__/therapist-profile-route.functional.test.ts`, `ui/src/pages/__tests__/TherapistProfile.functional.test.tsx`, and `tests/fiscal-profile-and-recipient-fields.test.tsx` with minimal edits to existing tests (1 line in `db.test.ts`). Minor verbosity in the two 100+ line multi-entity tests in `db.test.ts` and `Math.random()` IDs in `fiscal-profile-and-recipient-fields.test.tsx`.

## 4. Time, tokens and stops

### 4.1 Active time

**Method:** `measure.py` finds no human turn in A and B, because the app wraps the first message, so active time is the parent transcript's first to last entry. Nothing waited on the user, so that equals wall time. Direct's figure is measure.py's single turn (5.0 min).

| Phase | Direct | A | B |
|---|---|---|---|
| Start and plan | 0.6 (reading) | 1.0 | 1.2 |
| Red (Direct: tests) | 2.2 | – | 4.1 |
| Green (Direct: feature code) | 1.5 | – | 4.2 |
| Build (A) | – | 4.8 | – |
| Red again | – | – | 1.3 |
| Green again | – | – | 1.1 |
| Refactor | – | (skipped) | 1.5 |
| Review | – | 1.0 | 1.0 |
| Check and commit (Direct) / wrap-up | 0.7 | 0.2 | 0.2 |
| **Total** | **5.0** | **6.8** | **14.4** |

Phases are cut at sheep boundaries (A, B) and at Direct's first code write, first test write and final check (`measure.py` manifest below).

### 4.2 Tokens and cost

**Method:** `measure.py`: usage summed once per `message.id` over the parent and its subagents, priced from `.claude/skills/test-run/references/prices.json`. API-equivalent list price, not plan billing.

| Phase | Direct | A | B |
|---|---|---|---|
| Start and plan | $0.34 | $0.45 | $0.42 |
| Red / tests | $0.37 | – | $0.92 |
| Green / feature code | $0.42 | – | $0.89 |
| Build | – | $1.04 | – |
| Red again + green again | – | – | $0.17 + $0.11 |
| Refactor | – | – | $0.23 |
| Review | – | $0.20 | $0.20 |
| Commit / wrap-up | $0.07 | $0.04 | $0.04 |
| **Total** | **$1.20** | **$1.73** | **$2.97** |

By sheep alone (without the parent's share in each phase): A plan $0.23, build $1.00, review $0.17, parent $0.32. B plan $0.24, red $0.87 + $0.11, green $0.87 + $0.09, refactor $0.20, review $0.17, parent $0.41.

Structure: A's overhead over Direct is $0.53, about plan + review + the parent. B's overhead of $1.77 is the same bookkeeping plus a second full pass over the code: red and green each read the codebase from cold ($0.87 each, against Direct's $0.79 for both).

### 4.3 Every stop

| # | Run | Who stopped | Why | Within the rules? | Avoidable? |
|---|---|---|---|---|---|
| 1 | Direct (before start) | the app | folder-trust prompt for `jung-tr7-direct` went unanswered; nothing ran | yes | yes, by opening the folder once beforehand |

No run stopped, asked a question or needed a nudge. The green→red handback in B is a rework loop, not a stop.

## 5. Root causes

1. **Splitting red from green costs a second cold read of the codebase.** B's red and green each spent about $0.87 and 4 minutes, mostly reading the same files (red's first 100 s are reads and planning). Direct did both in $0.79 and 3.7 min. This is most of B's extra $1.77, and it doesn't shrink with task size. (§4.2)
2. **Red fixes UI names without running the old tests that use them.** Red chose a button named exactly "Save" on a page whose existing tests find "Save" on the whole page. It ran only its own file, so green found the clash and handed back: $0.28 and 2.4 min. Direct and A hit the same clash and renamed the button in seconds. (§3.2, log.md)
3. **Review still reads `spec.md` (Design included) and `log.md` first.** Both reviews read both files in their first two seconds, against `review-execution/SKILL.md` line 14 ("Leave `spec.md` and `log.md` until step 4 … Never read `spec.md`'s Design"). No measurable harm this time: both passed sound code, and B's still found the bad-body defect.
4. **A's build sheep skipped refactor.** Its final message says *"build skipped the separate refactor passes beyond Biome formatting"*, against `build-task/SKILL.md` step 4. The code didn't need much, so the cost of skipping was nil here, but the rule is ignored.
5. **No probe or rule covers malformed request bodies.** All three wrote the same `typeof body === "object" … : {}` fallback, which turns garbage into an all-null save. Only B's review noticed, and as `[minor]` it did not route back. (§3.1)

## 6. What Direct did that A and B did not

- Committed and listed its decisions. A and B stopped at `review: pass` on purpose, so their numbers carry no commit, sync or ship.
- Kept the fiscal form in its own component.
- Wrote more, smaller tests at three levels (18 cases). It left the partner form without a UI test, and said so: *"I added no component-level test for the partner form, because the fake API doesn't serve partners."*

## 7. Follow-ups (proposals; not decided)

1. **Red runs the existing tests that cover the files its contract touches** (or the whole `test:all`) before handing over, and adjusts them as part of red. It would have removed B's handback here ($0.28, 2.4 min). *(2)*
2. **Hand red's reading to green**: red writes a short "where things are" note (files, helpers, line anchors) for green, so green doesn't read the codebase from cold. At best about half of green's $0.87. *(1)*
3. **Make review's reading order mechanical**: give review only the code path and the test commands first, and the spec (without Design) after its first verdict. *(3)*
4. **Make A's build report its refactor pass** in its `Result:` line, so Shinobu can see it was skipped. *(4)*
5. **Add a malformed-body row to the spec template's edge cases** for any new write endpoint. *(5)*

## 8. Method and sources

| | |
|---|---|
| Transcripts | Direct `~/.claude/projects/-home-castlemill-repositories-jung-tr7-direct/947b51db-….jsonl`; A `~/.claude/projects/-home-castlemill-repositories-shinobu/6b694ae6-….jsonl` + `subagents/` (3); B `…/47ca0d8a-….jsonl` + `subagents/` (7). Matched by the session's first prompt (`shinobu start jung-tr7-a/b`), excluding the orchestrator's own transcript. Copies in `~/repositories/shinobu-test-runs/tr7/backup/<run>/transcripts/`. |
| Manifests | `/tmp/claude-1000/s/087891250600/scratchpad/manifest.json` (totals), `m2.json` (one run per sheep), `m3.json` (phases) |
| Code | `backup/<run>/code.diff` + `untracked.tgz` applied on `origin/tr7/base` in `tr7/co/<run>` (one commit each); the reference cloned at `20d37a6` in `tr7/co/ref`; the base in `tr7/co/base`. The run folders were only read. |
| Checks | in the copies: `pnpm test:all` twice (24–25 s each, all green first time), `pnpm check`, `pnpm typecheck`; probes; breaks (`tr7/probes/breaks.py`, `run-breaks.sh`, results `tr7/co/breaks-<run>.tsv`, logs `brk-*.log`; the six serial reruns `rerun-breaks.sh`, logs `brk2-*.log`) |
| Contamination | every tool call in all 13 transcripts scanned for `20d37a6`, `facturas`, `shinobu_test_runs`, other jung checkouts and `shinobu-test-runs/tr7` other than the spec file. The only hits are the sheep prompts repeating the "never read" instruction. |
| LLM judge (retroactive, 2026-12-11) | Scored blind by dedicated `code-quality-judge` (`Gemini 4 Neon (Medium)`) under rubric `v1` (`workflow-runtime/skills/test-run/references/llm-judge.md`), single-output 1–5 referenceless G-Eval (no pairwise). Diffs from `tr7/backup/{direct,a,b}/code.diff` + `untracked.tgz` and `0e3d8a2..20d37a6` (excluding `docs/future-tasks/*` and `.gitignore`) were anonymized and randomized (`Candidate 1` = Reference, `Candidate 2` = Direct, `Candidate 3` = B, `Candidate 4` = A); raw outputs under `~/repositories/shinobu-test-runs/retro-judge/outputs/`. |

**Limits:** one run each, on one task. Costs are list-price equivalents. The app adds text to the sessions it starts, and A's and B's get notices naming earlier sessions. The spec names the database columns, so this task tests building more than designing; that explains why the three backends came out nearly the same. The reference was built by a stronger model (Gemini 4 Carbon, Gemini's Opus-class model; its last turn ran on Sonnet 5.5) from the same handoff: checking the original Antigravity sessions (`~/.gemini/antigravity/brain/a0659a92-…` planning, `35e20d7f-…` building) shows `5.2-spec.md` matches that handoff almost word for word. The builder could also read the updated 0.5 design doc (invoice types, IRPF rationale), which the runs had only in its older form. Carbon asked no questions during the build. The reference's seed, `.gitignore` and doc changes came from user follow-ups after the build, not from the spec. Direct's session doesn't load Shinobu's instructions or the user's Shinobu notes. Active time includes tool runtime. Breaks were run four codebases in parallel, which affects only their timing, not their outcome.
