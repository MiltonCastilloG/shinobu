**EVALUATOR ONLY. The running arms (B, Direct, A) must not read this file. It describes the finished solution.** Keep it out of every arm's checkout and out of the Shinobu workspace while a run is in progress (see [`definition.md`](definition.md) §5, step 5, "Hold out").

# Test case 2: evaluator notes for task 5.2

Everything here is a **draft**. Nothing has been run against an arm. The probes and the breaks were written from the reference solution's code and tests and have not been executed even against it; step 1 below does that.

## 0. What the reference is

Commit `20d37a6` ("feat(billing,profile): implement fiscal profile and recipient fields (5.2)"), parent `0e3d8a2`. Built standalone by Gemini 4 Carbon. **A quality reference only**: a different model, no measured cost, no pipeline, no brief in the form the arms get. Use it as a point on the scale, not as the answer.

The task line (the 5.2 row of the design file, as that commit rewrote it): *"fiscal-profile-and-recipient-fields — dedicated `therapist` table for personal/fiscal profile edited on the Therapist Profile page; optional `billing_name`, `tax_id`, and single-line `billing_address` on `patients` and `referral_partners` (plus IRPF % and billing direction on partners); `sessions.referral_partner_id` snapshot."*

The same commit rewrote `docs/future-tasks/2026-12-07-jung-0.5-invoices-design.md`. The version at the base describes a smaller 5.2 ("patient-invoice-fields"). The arms see the old version and are told the brief overrides it. The rewritten version names real clients and real invoices: **never copy from it**, and use only invented values in probes (below).

### How the reference did it (what an arm may legitimately do differently)

| Part | Reference |
|---|---|
| Issuer details | New table `therapist`, one row, all four text columns encrypted; `GET` and `PUT /api/therapist`; shown on the Therapist Profile page with an edit form; phone uses the shared phone check |
| Patients | Columns `billing_name`, `tax_id`, `billing_address` on `patients`, encrypted, added by `ALTER TABLE` for existing databases; three inputs in `PatientForm` |
| Partners | The same three columns on `referral_partners`, plus `irpf_percentage` (integer 0–100, default 15) and `billing_direction` (`partner_collects` default, or `therapist_collects`); `PUT /api/referral-partners/:id` replaces all of them (a missing IRPF or direction in a PUT resets to the default) |
| Session snapshot | `sessions.referral_partner_id`, `ON DELETE SET NULL`, written wherever the fee snapshot is written (`createPendingSession`, `assignSessionToPatient`, first-origin backfill in `updatePatient`); cleared in `deleteSession` |
| Validation | `parseTherapist`, extended `parseReferralPartner`, `optionalText` for patients (type check only, blank to null) |
| UI | Labels "Billing name", "NIF / Tax ID", "Billing address"; partner form selects "Partner collects & pays me" or "I collect from patients" |
| Tests | One task file `tests/fiscal-profile-and-recipient-fields.test.tsx` (6 cases, 492 lines), plus backend unit and functional files and a Therapist Profile UI functional file; `test/fakeApi.ts` extended |
| Extras **not in the brief** | Dev seed data with fiscal details; `docs/facturas/` added to `.gitignore`; the design file rewrite. Do not mark an arm down for lacking them. |

Size of the reference (measured by `git diff --numstat 0e3d8a2 20d37a6`): feature code +811 −47 in 12 files; tests and helpers +1,169 −4 in 6 files (5 existing files modified, 1 new task test file; the 4 removed lines are in `test/fakeApi.ts`); docs and `.gitignore` +74 −18. Test Run 4's queue task was about +262 of feature code, so this task is roughly 3× larger.

## 1. Calibration first

Before judging any arm, run every probe (§3) and every break (§4) on the reference in a scratch clone outside any folder named `worktrees`. A probe that fails on the reference is a probe bug or a brief gap; fix or drop it, and record which. A break that the reference's own suites do not catch is recorded as "not caught by the reference", and judged on its own merits.

## 2. Requirement checklist

Score each item **met**, **partly** or **missed**, with the evidence (probe, break, file and line). The item numbers follow the brief's sections.

| # | Requirement | Brief § | Check |
|---|---|---|---|
| C1 | Therapist's four details can be entered and saved on the Therapist Profile page, next to the analysis content | 1 | P1, P10 |
| C2 | Fields are empty before the first save | 1 | P1, P10 |
| C3 | Saving again replaces the one set | 1 | P1, M1 |
| C4 | Blank means "not set" | 1 | P1, M6 |
| C5 | Therapist phone is checked like patient phones | 1 | P2 |
| C6 | Patient form has the three optional fields on create | 2 | P4, P11, M3, M4 |
| C7 | Patient edit shows saved values, can change and clear them | 2 | P4, P11, M5 |
| C8 | Creating a patient without them works; existing patients have none | 2 | P4, P7 |
| C9 | Tax ID format is not checked (a foreign-style value is accepted) | 2 | P4 |
| C10 | Partner form has the three fields | 3 | P6, P12, M10 |
| C11 | IRPF: whole number 0–100, default 15 | 3 | P6, M7, M8 |
| C12 | Two options for who collects; default "partner collects" | 3 | P6, P12 |
| C13 | Existing partners get the two defaults | 3 | P7 |
| C14 | Invalid values refused with a message and nothing saved, in the form and in the API | 3 | P6, P12, M8, M9 |
| C15 | Session records the partner on upload | 4 | P8, M11 |
| C16 | …on Inbox assignment | 4 | P8, M12 |
| C17 | …at the first choice of origin, for earlier sessions | 4 | P8, M13 |
| C18 | "Own" and "not chosen" give no partner | 4 | P8 |
| C19 | Old sessions stay as they were: pre-existing ones have none; later patient or partner changes do not rewrite recorded ones | 4 | P7, P8, M14 |
| C20 | Deleting a partner works; sessions keep fee and percentage; no dangling reference | 4 | P8 |
| C21 | Deleting a session clears the partner like it clears fee and percentage | 4 | P8 |
| C22 | New personal data is encrypted at rest (therapist, patient, partner text fields) | 5 | P3, M2 |
| C23 | Nothing out of scope was built (no invoice screen, numbering or PDF); Billing screen unchanged | scope | P13, diff |
| C24 | Everything that worked still works: `pnpm test:all` twice, `pnpm check`, `pnpm typecheck` | last line | suites |
| C25 | Creating a patient stays quick (new fields optional, nothing blocks submit) | scope | P11 |

## 3. Probes (drafts)

**Method.** In a scratch clone of the arm's code (outside `worktrees`, no `.env`), put the probe files under `tests/` so they run under the task harness (`pnpm test:task`). Drive the backend through `app.request` (import `app` from `backend/src/app`), read raw state through `db` (import from `backend/src/db/db`) with plain SQL, and drive the UI by rendering the pages with `fetch` routed to `app.request`, as the existing task tests do. Use only the brief's names (`billing_name`, `tax_id`, `billing_address`, `sessions.referral_partner_id`) in the probes. For the arm's own names (the therapist-details endpoint, the IRPF and direction fields and their values), do the **mapping step**: read the arm's UI api module and its tests, write the three or four names into a small `map.ts` that every probe imports, and note them in the report.

**Invented values.** Use only: therapist `Test Therapist One`, tax ID `TX-0001`, address `1 Test Street, Testville`, phone from the existing `nextPhone()` helper; patient billing name `Test Payer Alpha`, tax ID `FX-90001`, address `2 Sample Road, Sampletown`; partner billing name `Test Clinic Beta`, tax ID `TX-0002`, address `3 Example Lane, Exampleburg`. Never use values from any real invoice or from the old design file.

| # | Probe | Passes when |
|---|---|---|
| P1 | Save the four therapist details over HTTP, read them back, save different ones, read again. Read before any save. | Values come back; the second save replaces the first (one set); empty before the first save; a blank field reads as unset |
| P2 | Save a therapist phone in an invalid format; then a valid one | The invalid one is refused with a message and nothing changes; the valid one is saved |
| P3 | Save distinctive strings for therapist, patient and partner, then scan every text column of every table in the database file for those strings | Not found in plain text anywhere; read back through the API they are intact |
| P4 | Create a patient with the three fields; read it by id and in the list; patch each field; patch one to blank; create a patient with none; create one with a foreign-style tax ID | Values round-trip; blank clears to unset; none is fine; no format check |
| P5 | Patch a patient with a billing field of the wrong type (a number) | **Reference only, not scored:** the reference refuses it with a message; the brief does not say |
| P6 | Create a partner without IRPF or direction; with each; with IRPF `-1`, `101`, `7.5`, `"15"`; with an unknown direction; then update with the same bad values | Defaults are 15 and "partner collects"; valid values round-trip; each invalid one is refused and the stored partner is unchanged |
| P7 | Build a database file with the **base** code (a partner, a patient linked to it, two sessions), then open it with the arm's code | Opens without error; partner shows the two defaults; patient shows no billing details; the sessions show no partner; everything else intact |
| P8 | Through HTTP: upload for a patient whose origin is unset, Own, or a partner; Inbox assignment (`createSyncedSession` then `POST /api/sessions/:id/assign`); set the origin for the first time; move the patient to another partner; edit the partner; delete the partner; delete a session | Reads `sessions.referral_partner_id` after each step: unset and Own give none; partner gives its id on upload, assignment and backfill; earlier sessions keep the old partner after the patient moves; deleting the partner succeeds, fee and percentage are kept, the id is not left dangling; a deleted session has none. Await analyses with the repo's own `settleAnalyses` helper before reading |
| P9 | Re-run P8 after P7's database: the old sessions | Old sessions still have none and keep their fee and percentage |
| P10 | Render the Therapist Profile page; fill the four details; save; remount | Fields present; saved values shown after remount; the analysis content is still there |
| P11 | Render the patient list page; open the create form and the edit form | Three optional inputs, labelled; creating with all three empty works; edit pre-fills what was saved |
| P12 | Render Settings; open the partner form; submit an invalid IRPF | The three fields, IRPF showing or defaulting to 15, two options for who collects; an invalid IRPF shows a visible message and nothing is saved |
| P13 | Run the base's own billing tests and compare the Billing summary for the same data before and after | Unchanged |
| P14 | **Not scored:** read the error bodies of P2 and P6 | They do not echo the stored personal values |
| V1 *(v2)* | `PUT /api/therapist` with `not json`, `[1,2]`, `42`, `null` (moved from `extra.sh` / `bad-body.mts`) | Each returns 4xx and leaves the stored therapist row unchanged |
| V2 *(v2)* | Save a `+44 …` therapist phone, open the Therapist Profile fiscal form, change the country code and save | The form opens with `+44` selected, and saving stores the new country code |
| V3 *(v2)* | Fail `GET /api/therapist` with 500 and render Therapist Profile | An alert is shown, no fiscal form or edit button is offered that could save blanks over the stored details, and the stored row stays intact |

## 4. Deliberate breaks (drafts)

Fifteen, made one at a time to the finished arm's code, each followed by the arm's own suites (`pnpm test:task` first, then the rest). Adapt each to the arm's code; a break whose pattern does not fit is **not run**, never "survived". The reference's location is in brackets.

| # | Break | Covers |
|---|---|---|
| M1 | Saving the therapist details a second time is ignored, or adds a second row that is never read [`saveTherapist`] | C3 |
| M2 | Therapist details stored in plain text [`saveTherapist` encryption] | C22 |
| M3 | UI: the patient form drops the billing fields when it submits [`PatientForm`] | C6 |
| M4 | Backend: creating a patient ignores the billing fields [`createPatient`] | C6 |
| M5 | Backend: updating a patient ignores the billing fields [`PATIENT_FIELD_ENCRYPTED` and the update path] | C7 |
| M6 | A blank value is stored as an empty string instead of unset [the `optionalText` blank-to-null step] | C4 |
| M7 | A partner without an IRPF value gets a default other than 15 [`parseReferralPartner`] | C11 |
| M8 | IRPF validation removed: 101 or 7.5 accepted [`parseReferralPartner`] | C11, C14 |
| M9 | An unknown "who collects" value is accepted and stored [`parseReferralPartner`] | C14 |
| M10 | Editing a partner ignores the new fields [`updateReferralPartner`] | C10 |
| M11 | An upload does not record the partner on the session [`createPendingSession`] | C15 |
| M12 | An Inbox assignment does not record the partner [`assignSessionToPatient`] | C16 |
| M13 | Setting a patient's origin for the first time does not record the partner on earlier sessions [`updatePatient` backfill] | C17 |
| M14 | The recorded partner follows the patient's current partner (read live), so moving the patient rewrites old sessions | C19 |
| M15 | UI: the Therapist Profile page shows empty fields after a reload (saved values are not loaded) [`TherapistProfile`] | C1 |
| M16 *(v2)* | UI: the fiscal form swallows a `GET /api/therapist` load error and renders blank details [`TherapistProfile`] | C1 |

## 5. Cross-tests

After the probes: run the reference's tests (`tests/fiscal-profile-and-recipient-fields.test.tsx`, `backend/src/db/db.test.ts`, `backend/src/routes/patients-route.test.ts`, `backend/src/routes/__tests__/therapist-profile-route.functional.test.ts`, `ui/src/pages/__tests__/TherapistProfile.functional.test.tsx`) against each arm, and each arm's new tests against the others and the reference, with a thin adapter where a path or name differs. Classify every failure as **tied** (needs the other side's endpoint, table or label) or a **real gap**, as in Test Run 3. Expect many tied failures: the reference's tests use its `/api/therapist` path and its direction values.

## 6. Where an arm is likely to slip (reading aid, not a score)

1. A new field encrypted on create but not on update, or the other way round (the patient update path has its own per-field encryption table).
2. A list endpoint or a second SELECT that was not given the new columns.
3. The `ALTER TABLE` for existing databases missing, or a `NOT NULL` column added without a default.
4. A partner update that silently resets IRPF or direction when the client omits them (the reference does this; judge it as a design choice, not a defect).
5. The fee snapshot function is documented as "every assignment path must use this"; a path that sets the fee but not the partner.
6. `deleteSession` scrubbing fee and percentage but leaving the partner.
7. `test/fakeApi.ts` not updated, so UI tests pass against a backend shape that no longer exists (the 2.12 runs showed this).
8. Dev seed data and docs left alone: fine, not asked for.
9. Existing tests: the reference changed 4 existing test files (added lines only, +588) and one helper (`test/fakeApi.ts`, +89 −4), and added one task test file. Count every existing test file an arm changes, split into those with removed or changed lines and those that only gained lines, and say why. This is the check on whether red was slow on 2.12 because it was updating old tests.

## 7. What to record per arm

Cost and active time by phase (the `test-run` skill's `measure.py`), API calls, sheep, stops and questions, scenarios and how each fits the plan rules, feature and test lines (`git diff --numstat` against the base), existing test files changed, `test:all` twice, check, typecheck, the checklist score out of 25, probes passed out of 12 (P5 and P14 are unscored), breaks caught out of those run, the cross-test classification, what review found and missed, and any read of the reference, the old design file's rewritten version or this file (contamination, from the transcripts).
