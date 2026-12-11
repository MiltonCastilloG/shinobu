const root = process.argv[2];
const m = await import(`${root}/backend/src/db/db.ts`);
const db = m.db;
const partners = m.listReferralPartners(db);
const patient = m.getPatient(db, db.prepare("SELECT id FROM patients").get().id);
const sessions = db.prepare("SELECT id, fee_cents, referral_percentage, referral_partner_id FROM sessions").all();
const fk = db.prepare("PRAGMA foreign_key_check").all();
console.log(JSON.stringify({ partner: partners.map((p) => ({ name: p.name, percentage: p.percentage, irpf: p.irpf_percentage, dir: p.billing_direction, bn: p.billing_name })), patient: patient && { name: patient.name, bn: patient.billing_name, tax: patient.tax_id, addr: patient.billing_address, partner: patient.referral_partner_id }, sessions, fk }));
