# Jung 0.5, task 5.2: fiscal-profile-and-recipient-fields

This is the settled spec. It replaces what `docs/future-tasks/2026-12-07-jung-0.5-invoices-design.md` says about 5.2, which is an older and smaller version.

## Goal

Implement all schema, API, and UI changes to existing entities needed before invoice generation (5.3–5.5).

## 1. Database changes (db.ts)

Follow the existing PRAGMA table_info + ALTER TABLE migration pattern and encryptField / decryptField encryption-at-rest rules:
- New dedicated therapist table (separate from settings and therapist_profile, single-row for 0.5 but structured as its own table for future flexibility):
  - id INTEGER PRIMARY KEY AUTOINCREMENT (or CHECK (id = 1) if single-row enforced; either way keep it clean)
  - full_name TEXT (encrypted)
  - tax_id TEXT (encrypted — NIF/DNI)
  - billing_address TEXT (encrypted — single-line freeform address)
  - phone TEXT (encrypted)
  - updated_at TEXT NOT NULL CHECK (updated_at GLOB '${DATE_TIME_GLOB}') (Madrid time via madridDateTime())
- patients table — add three optional nullable columns (all encrypted, never required):
  - billing_name TEXT (optional legal/payer name override, e.g. a parent who pays for a child)
  - tax_id TEXT (NIF / DNI / foreign tax ID — do not restrict to Spanish NIF format; international IDs like X900001 must be accepted)
  - billing_address TEXT (single-line freeform address)
- referral_partners table — add:
  - billing_name TEXT (nullable, encrypted)
  - tax_id TEXT (nullable, encrypted)
  - billing_address TEXT (nullable, encrypted — single-line freeform)
  - irpf_percentage INTEGER NOT NULL DEFAULT 15 CHECK (irpf_percentage BETWEEN 0 AND 100 AND irpf_percentage = CAST(irpf_percentage AS INTEGER))
  - billing_direction TEXT NOT NULL DEFAULT 'partner_collects' CHECK (billing_direction IN ('partner_collects', 'therapist_collects'))
- sessions table — add partner attribution snapshot:
  - referral_partner_id INTEGER REFERENCES referral_partners(id) ON DELETE SET NULL
  - Snapshot it in getPatientFeeSnapshot() and every session assignment path alongside fee_cents and referral_percentage (including the one-time backfill in updatePatient() when a patient's origin is first set from unset).
  - Keep deleteReferralPartner() safe with ON DELETE SET NULL (or preserve historical behavior without breaking foreign keys).

## 2. Backend API & validation

- Therapist personal/fiscal profile: add GET and PUT endpoints (e.g. /api/therapist or alongside therapist-profile-route.ts), validating optional trimmed strings (blank → null, phone validated with phoneFormatError when provided).
- Patients: extend patient-input.ts (parseNewPatient, parsePatientUpdate) and patient routes to accept and return decrypted billing_name, tax_id, and billing_address.
- Referral partners: extend referral-partner-input.ts and referral-partners-route.ts to accept and return billing_name, tax_id, billing_address, irpf_percentage (default 15, integer 0..100), and billing_direction (default 'partner_collects').

## 3. Frontend UI

- Therapist Profile page (TherapistProfile.tsx): add a personal/fiscal details section (full legal name, NIF/Tax ID, single-line billing address, phone) on this same page alongside the existing clinical/business/structure analysis.
- Patient form (PatientForm.tsx): add optional inputs for billing_name, tax_id, and single-line billing_address. (Keep it clean and working; dedicated UX polish/progressive disclosure for PatientForm is tracked next in Task 5.2.1.)
- Referral partners UI (ReferralPartners.tsx): add optional billing_name, tax_id, single-line billing_address, irpf_percentage (default 15), and billing_direction (Partner collects & pays me vs. I collect from patients).
- Update ui/src/types.ts, API clients in ui/src/api/, and test/fakeApi.ts.

## 4. Tests & verification

- Backend DB & route tests: encryption round-trip for all new text fields, migration on existing DBs, validation edge cases (international tax IDs accepted, irpf_percentage bounds, billing_direction enum), and sessions.referral_partner_id snapshotting on upload, Inbox assign, and first-time origin backfill.
- UI & Gherkin-style functional tests matching existing suites.
- Run backend unit/route tests, functional tests, UI tests, and Biome checks before finishing.

## Out of scope for 5.2

- Invoice tables, numbering series, Invoices view, facturas rectificativas, and PDF generation (Tasks 5.3–5.5).
- PatientForm UX redesign / collapsing fields (Task 5.2.1).
