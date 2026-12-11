const root = process.argv[2];
const m = await import(`${root}/backend/src/db/db.ts`);
const db = m.db;
const partner = m.createReferralPartner(db, { name: "Old Clinic", phone: null, email: null, percentage: 25 });
const patient = m.createPatient(db, "Old Patient", null, "Single", { phone: "+34 600 999001", session_fee_cents: 5000, referral_partner_id: partner.id });
m.createPendingSession(db, patient.id, "old transcript one", "Single", "2026-10-01");
m.createPendingSession(db, patient.id, "old transcript two", "Single", "2026-10-02");
console.log("built", partner.id, patient.id);
