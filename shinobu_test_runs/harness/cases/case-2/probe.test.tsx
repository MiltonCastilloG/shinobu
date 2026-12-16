// TR7 evaluator probes (P1-P4, P6, P8, P10-P12). Invented values only.
import { nextPhone, sessionForm, settleAnalyses } from "@jung-test/backendHelpers";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import PatientList from "../ui/src/pages/PatientList";
import Settings from "../ui/src/pages/Settings";
import TherapistProfile from "../ui/src/pages/TherapistProfile";

const { app } = await import("../backend/src/app.js");
const { createSyncedSession, db } = await import("../backend/src/db/db.js");

const T = { full_name: "Test Therapist One", tax_id: "TX-0001", billing_address: "1 Test Street, Testville" };
const PB = { billing_name: "Test Payer Alpha", tax_id: "FX-90001", billing_address: "2 Sample Road, Sampletown" };
const RB = { billing_name: "Test Clinic Beta", tax_id: "TX-0002", billing_address: "3 Example Lane, Exampleburg" };

async function call(path: string, method = "GET", body?: unknown) {
	const res = await app.request(path, {
		method,
		headers: { "content-type": "application/json" },
		body: body === undefined ? undefined : typeof body === "string" ? body : JSON.stringify(body),
	});
	const text = await res.text();
	let parsed: any = null;
	try { parsed = JSON.parse(text); } catch { parsed = text; }
	return { status: res.status, body: parsed };
}
const ok = (s: number) => s >= 200 && s < 300;
function dumpAll(): string {
	const tables = db.prepare("SELECT name FROM sqlite_master WHERE type='table'").all() as { name: string }[];
	return tables.map((t) => JSON.stringify(db.prepare(`SELECT * FROM "${t.name}"`).all())).join("\n");
}
async function newPatient(extra: Record<string, unknown> = {}) {
	const r = await call("/api/patients", "POST", { name: `P${Math.random()}`, therapy_type: "Single", phone: nextPhone(), ...extra });
	return r;
}
async function newPartner(extra: Record<string, unknown> = {}) {
	return call("/api/referral-partners", "POST", { name: `Partner ${Math.random()}`, percentage: 20, ...extra });
}
const sessionPartner = (id: number) =>
	(db.prepare("SELECT referral_partner_id, fee_cents, referral_percentage FROM sessions WHERE id = ?").get(id) as any);

beforeEach(() => {
	db.exec("DELETE FROM sessions; DELETE FROM patients; DELETE FROM referral_partners;");
	try { db.exec("DELETE FROM therapist"); } catch {}
});
afterEach(() => cleanup());

describe("backend probes", () => {
	it("P1 therapist details round-trip, replace, empty before save, blank unset", async () => {
		const before = await call("/api/therapist");
		expect(ok(before.status)).toBe(true);
		for (const k of ["full_name", "tax_id", "billing_address", "phone"]) expect(before.body?.[k] ?? null).toBeNull();
		const phone = nextPhone();
		expect(ok((await call("/api/therapist", "PUT", { ...T, phone })).status)).toBe(true);
		const r1 = await call("/api/therapist");
		expect(r1.body).toMatchObject({ ...T, phone });
		expect(ok((await call("/api/therapist", "PUT", { full_name: "Test Therapist Two", tax_id: "TX-0009", billing_address: "   ", phone })).status)).toBe(true);
		const r2 = await call("/api/therapist");
		expect(r2.body).toMatchObject({ full_name: "Test Therapist Two", tax_id: "TX-0009", billing_address: null });
		expect((db.prepare("SELECT COUNT(*) AS n FROM therapist").get() as any).n).toBe(1);
	});

	it("P2 therapist phone checked", async () => {
		const phone = nextPhone();
		await call("/api/therapist", "PUT", { ...T, phone });
		const bad = await call("/api/therapist", "PUT", { ...T, full_name: "Changed", phone: "12" });
		expect(bad.status).toBe(400);
		expect(typeof bad.body?.error).toBe("string");
		expect((await call("/api/therapist")).body).toMatchObject({ full_name: T.full_name, phone });
	});

	it("P3 new personal data encrypted at rest, intact through API", async () => {
		await call("/api/therapist", "PUT", { ...T, phone: nextPhone() });
		const p = await newPatient(PB);
		const r = await newPartner(RB);
		const dump = dumpAll();
		for (const v of [...Object.values(T), ...Object.values(PB), ...Object.values(RB)]) expect(dump).not.toContain(v);
		expect((await call(`/api/patients/${p.body.id}`)).body).toMatchObject(PB);
		expect((await call("/api/referral-partners")).body.find((x: any) => x.id === r.body.id)).toMatchObject(RB);
		// patch path is encrypted too
		await call(`/api/patients/${p.body.id}`, "PATCH", { billing_name: "Test Payer Gamma" });
		expect(dumpAll()).not.toContain("Test Payer Gamma");
	});

	it("P4 patient billing fields round-trip, patch, clear, none, foreign id", async () => {
		const p = await newPatient(PB);
		expect(p.status).toBe(201);
		expect((await call(`/api/patients/${p.body.id}`)).body).toMatchObject(PB);
		expect((await call("/api/patients")).body.find((x: any) => x.id === p.body.id)).toMatchObject(PB);
		await call(`/api/patients/${p.body.id}`, "PATCH", { tax_id: "FX-90002" });
		await call(`/api/patients/${p.body.id}`, "PATCH", { billing_address: "" });
		expect((await call(`/api/patients/${p.body.id}`)).body).toMatchObject({ billing_name: PB.billing_name, tax_id: "FX-90002", billing_address: null });
		const none = await newPatient();
		expect(none.status).toBe(201);
		expect(none.body).toMatchObject({ billing_name: null, tax_id: null, billing_address: null });
		const foreign = await newPatient({ tax_id: "X900001" });
		expect(foreign.status).toBe(201);
		expect(foreign.body.tax_id).toBe("X900001");
	});

	it("P6 partner IRPF and direction defaults, values, refusals", async () => {
		const d = await newPartner();
		expect(d.body).toMatchObject({ irpf_percentage: 15, billing_direction: "partner_collects" });
		const v = await newPartner({ irpf_percentage: 7, billing_direction: "therapist_collects" });
		expect(v.body).toMatchObject({ irpf_percentage: 7, billing_direction: "therapist_collects" });
		for (const bad of [{ irpf_percentage: -1 }, { irpf_percentage: 101 }, { irpf_percentage: 7.5 }, { irpf_percentage: "15" }, { billing_direction: "nobody" }]) {
			const n = (await call("/api/referral-partners")).body.length;
			const r = await newPartner(bad);
			expect(r.status, JSON.stringify(bad)).toBe(400);
			expect((await call("/api/referral-partners")).body.length).toBe(n);
			const u = await call(`/api/referral-partners/${v.body.id}`, "PUT", { name: "Edited", percentage: 20, ...bad });
			expect(u.status, `PUT ${JSON.stringify(bad)}`).toBe(400);
			expect((await call("/api/referral-partners")).body.find((x: any) => x.id === v.body.id)).toMatchObject({ irpf_percentage: 7, billing_direction: "therapist_collects" });
		}
	});

	it("P8 session partner snapshot on upload, assign, backfill; stays after moves and partner delete; cleared on session delete", async () => {
		const p1 = (await newPartner()).body;
		const p2 = (await newPartner({ percentage: 30 })).body;
		const unset = (await newPatient()).body;
		const own = (await newPatient({ referral_partner_id: null })).body;
		const linked = (await newPatient({ referral_partner_id: p1.id, session_fee_cents: 6000 })).body;
		const up = async (pid: number, n: string) => {
			const r = await app.request(`/api/patients/${pid}/sessions`, { method: "POST", body: sessionForm(`${n}.txt`, `t ${n} ${Math.random()}`) });
			expect(r.status, await r.clone().text()).toBeLessThan(300);
			return ((await r.json()) as any).id as number;
		};
		const sUnset = await up(unset.id, "a");
		const sOwn = await up(own.id, "b");
		const sLinked = await up(linked.id, "c");
		const evt = `evt-${Math.random()}`;
		const synced = createSyncedSession(db, { calendarEventId: evt, eventTitle: "Session", scheduledStart: "2026-11-20T09:00:00.000Z", scheduledEnd: "2026-11-20T09:50:00.000Z", sessionDate: "2026-11-20", transcript: `t ${evt}`, contentHash: `h ${evt}` }) as number;
		expect((await call(`/api/sessions/${synced}/assign`, "POST", { patient_id: linked.id })).status).toBe(200);
		await settleAnalyses();
		expect(sessionPartner(sUnset).referral_partner_id).toBeNull();
		expect(sessionPartner(sOwn).referral_partner_id).toBeNull();
		expect(sessionPartner(sLinked).referral_partner_id).toBe(p1.id);
		expect(sessionPartner(synced).referral_partner_id).toBe(p1.id);
		// backfill on first origin choice
		expect(ok((await call(`/api/patients/${unset.id}`, "PATCH", { referral_partner_id: p2.id })).status)).toBe(true);
		expect(sessionPartner(sUnset).referral_partner_id).toBe(p2.id);
		// move linked patient to p2: old sessions keep p1
		await call(`/api/patients/${linked.id}`, "PATCH", { referral_partner_id: p2.id });
		await call(`/api/referral-partners/${p1.id}`, "PUT", { name: "Renamed", percentage: 50 });
		expect(sessionPartner(sLinked).referral_partner_id).toBe(p1.id);
		const sAfter = await up(linked.id, "d");
		await settleAnalyses();
		expect(sessionPartner(sAfter).referral_partner_id).toBe(p2.id);
		// delete p1: works, fee/percentage kept, no dangling id
		const keep = sessionPartner(sLinked);
		expect(ok((await call(`/api/referral-partners/${p1.id}`, "DELETE")).status)).toBe(true);
		const after = sessionPartner(sLinked);
		expect(after.referral_partner_id).toBeNull();
		expect(after.fee_cents).toBe(keep.fee_cents);
		expect(after.referral_percentage).toBe(keep.referral_percentage);
		expect((db.prepare("PRAGMA foreign_key_check").all() as any[]).length).toBe(0);
		// delete session clears partner (C21, noted only)
		await call(`/api/sessions/${sAfter}`, "DELETE");
		const del = db.prepare("SELECT referral_partner_id FROM sessions WHERE id = ?").get(sAfter) as any;
		console.log("PROBE C21 deleted-session partner:", del ? del.referral_partner_id : "row gone");
	});
});

function routeUi() {
	vi.stubGlobal("fetch", async (input: RequestInfo | URL, init?: RequestInit) => app.request(String(input), init));
}

describe("ui probes", () => {
	it("P10 therapist details on Therapist Profile page persist after remount, tabs still there", async () => {
		routeUi();
		const { unmount } = render(<TherapistProfile onBack={() => {}} />);
		await screen.findAllByRole("tab");
		const edit = screen.queryByRole("button", { name: /^edit (fiscal|personal|details)/i });
		if (edit) fireEvent.click(edit);
		const form = await screen.findByRole("form", { name: /fiscal|personal/i });
		const input = (re: RegExp) => within(form).getByLabelText(re) as HTMLInputElement;
		expect(input(/full legal name/i).value).toBe("");
		fireEvent.change(input(/full legal name/i), { target: { value: T.full_name } });
		fireEvent.change(input(/tax id/i), { target: { value: T.tax_id } });
		fireEvent.change(input(/billing address/i), { target: { value: T.billing_address } });
		fireEvent.click(within(form).getByRole("button", { name: /^(save|update)/i }));
		await waitFor(async () => expect((await call("/api/therapist")).body.full_name).toBe(T.full_name));
		unmount();
		render(<TherapistProfile onBack={() => {}} />);
		await screen.findAllByRole("tab");
		await screen.findByText((_, el) => (el instanceof HTMLInputElement ? el.value === T.full_name : el?.textContent === T.full_name), undefined, { timeout: 3000 }).catch(async () => {
			const e2 = screen.queryByRole("button", { name: /^edit (fiscal|personal|details)/i });
			if (e2) fireEvent.click(e2);
			const f2 = await screen.findByRole("form", { name: /fiscal|personal/i });
			expect((within(f2).getByLabelText(/full legal name/i) as HTMLInputElement).value).toBe(T.full_name);
		});
		expect(screen.getAllByRole("tab").length).toBeGreaterThanOrEqual(3);
	});

	it("P11 patient form: three optional inputs, create empty works, edit prefills", async () => {
		routeUi();
		render(<PatientList onSelectPatient={() => {}} />);
		await screen.findByRole("heading", { name: "Patients" });
		fireEvent.click(screen.getByRole("button", { name: "+ Add patient" }));
		let form = screen.getByRole("form", { name: "New patient" });
		fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Probe One" } });
		fireEvent.change(within(form).getByLabelText("Phone"), { target: { value: "611 222 333" } });
		fireEvent.change(within(form).getByLabelText(/billing name/i), { target: { value: PB.billing_name } });
		fireEvent.change(within(form).getByLabelText(/tax id/i), { target: { value: PB.tax_id } });
		fireEvent.change(within(form).getByLabelText(/billing address/i), { target: { value: PB.billing_address } });
		fireEvent.click(within(form).getByRole("button", { name: "Save" }));
		await waitFor(() => expect(screen.queryByRole("form")).toBeNull());
		fireEvent.click(screen.getByRole("button", { name: "+ Add patient" }));
		form = screen.getByRole("form", { name: "New patient" });
		fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Probe Two" } });
		fireEvent.change(within(form).getByLabelText("Phone"), { target: { value: "611 222 334" } });
		fireEvent.click(within(form).getByRole("button", { name: "Save" }));
		await waitFor(() => expect(screen.queryByRole("form")).toBeNull());
		expect((await call("/api/patients")).body.length).toBe(2);
		fireEvent.click(screen.getByRole("button", { name: /^Edit Probe One\b/ }));
		const edit = screen.getByRole("form", { name: /^Edit Probe One\b/ });
		expect((within(edit).getByLabelText(/billing name/i) as HTMLInputElement).value).toBe(PB.billing_name);
		expect((within(edit).getByLabelText(/tax id/i) as HTMLInputElement).value).toBe(PB.tax_id);
		expect((within(edit).getByLabelText(/billing address/i) as HTMLInputElement).value).toBe(PB.billing_address);
	});

	it("P12 partner form: fields, IRPF default 15, two directions, invalid IRPF refused visibly", async () => {
		routeUi();
		render(<Settings />);
		await screen.findByRole("heading", { name: "Referral partners" });
		fireEvent.click(await screen.findByRole("button", { name: "+ Add referral partner" }));
		const form = screen.getByRole("form", { name: "New referral partner" });
		within(form).getByLabelText(/billing name/i);
		within(form).getByLabelText(/tax id/i);
		within(form).getByLabelText(/billing address/i);
		const irpf = within(form).getByLabelText(/irpf/i) as HTMLInputElement;
		expect(irpf.value).toBe("15");
		const dir = within(form).getAllByRole("option");
		expect(dir.length).toBeGreaterThanOrEqual(2);
		fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Probe Clinic" } });
		fireEvent.change(within(form).getByLabelText(/percentage/i), { target: { value: "20" } });
		fireEvent.change(irpf, { target: { value: "101" } });
		fireEvent.click(within(form).getByRole("button", { name: "Save" }));
		await within(form).findByRole("alert");
		expect((await call("/api/referral-partners")).body.length).toBe(0);
	});
});

describe("v2 probes", () => {
	it("V1 malformed PUT /api/therapist body returns 4xx and leaves stored row unchanged", async () => {
		const phone = nextPhone();
		expect(ok((await call("/api/therapist", "PUT", { ...T, phone })).status)).toBe(true);
		for (const bad of ["not json", "[1,2]", "42", "null"]) {
			const res = await call("/api/therapist", "PUT", bad);
			expect(res.status, `body=${bad}`).toBeGreaterThanOrEqual(400);
			expect(res.status, `body=${bad}`).toBeLessThan(500);
			expect((await call("/api/therapist")).body, `after body=${bad}`).toMatchObject({ ...T, phone });
		}
	});

	it("V2 fiscal form selects saved +44 phone country code and saves a changed country code", async () => {
		expect(ok((await call("/api/therapist", "PUT", { ...T, phone: "+44 7700 900123" })).status)).toBe(true);
		routeUi();
		render(<TherapistProfile onBack={() => {}} />);
		await screen.findAllByRole("tab");
		const edit = screen.queryByRole("button", { name: /^edit (fiscal|personal|details)/i });
		if (edit) fireEvent.click(edit);
		const form = await screen.findByRole("form", { name: /fiscal|personal/i });
		const codeSelect = (within(form).queryByLabelText(/country code/i) ?? within(form).queryByRole("combobox")) as HTMLSelectElement | null;
		expect(codeSelect).not.toBeNull();
		await waitFor(() => expect(codeSelect!.value).toBe("+44"));
		fireEvent.change(codeSelect!, { target: { value: "+34" } });
		fireEvent.click(within(form).getByRole("button", { name: /^(save|update)/i }));
		await waitFor(async () => {
			const stored = (await call("/api/therapist")).body;
			expect(stored.phone).toMatch(/^\+34\b/);
			expect(stored.phone).toContain("7700");
		});
	});

	it("V3 failed GET /api/therapist shows an error and offers no fiscal form that could save blanks", async () => {
		const phone = nextPhone();
		expect(ok((await call("/api/therapist", "PUT", { ...T, phone })).status)).toBe(true);
		vi.stubGlobal("fetch", async (input: RequestInfo | URL, init?: RequestInit) => {
			const url = String(input);
			if (/\/api\/therapist(\?.*)?$/.test(url) && (!init?.method || init.method.toUpperCase() === "GET")) {
				return new Response(JSON.stringify({ error: "Failed to load therapist details" }), {
					status: 500,
					headers: { "content-type": "application/json" },
				});
			}
			return app.request(url, init);
		});
		render(<TherapistProfile onBack={() => {}} />);
		await screen.findByRole("alert");
		expect(screen.queryByRole("form", { name: /fiscal|personal/i })).toBeNull();
		expect(screen.queryByRole("button", { name: /^edit (fiscal|personal|details)/i })).toBeNull();
		expect((await call("/api/therapist")).body).toMatchObject({ ...T, phone });
	});
});
