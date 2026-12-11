import { createPatient, sessionForm } from "@jung-test/backendHelpers";
import { analysisResult } from "@jung-test/canned";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { resolve } from "node:path";
import PatientDetail from "../ui/src/pages/PatientDetail";
import SessionDetail from "../ui/src/pages/SessionDetail";
import { readdirSync, readFileSync, statSync } from "node:fs";
const IMPL = process.env.IMPL ?? "arm";
const ag = vi.hoisted(() => ({ impl: null as any, calls: [] as string[], active: 0, max: 0 }));
vi.mock("../backend/src/agent/analyze-transcript/agent.js", async (o) => ({ ...(await o() as any),
  analyzeTranscript: (t: string) => { ag.calls.push(t); return ag.impl(t); } }));
const { app } = await import("../backend/src/app.js");
const D: any = await import("../backend/src/db/db.js"); const db = D.db;
// The queue module: QUEUE_PATH, or the one non-test file under backend/src that exports requeuePendingSessions.
function findQueue(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => { const f = `${dir}/${n}`; if (statSync(f).isDirectory()) return findQueue(f);
    return /\.ts$/.test(n) && !/\.test\./.test(n) && /export (async )?function requeuePendingSessions/.test(readFileSync(f, "utf8")) ? [f] : []; });
}
const found = process.env.QUEUE_PATH ? [resolve(process.cwd(), process.env.QUEUE_PATH)] : findQueue(resolve(process.cwd(), "backend/src"));
if (found.length !== 1) throw new Error(`queue module: expected 1, found ${found.length}: ${found.join(", ")}; set QUEUE_PATH`);
const qp = found[0];
const Q: any = await import(/* @vite-ignore */ resolve(process.cwd(), qp));
const enq = (id: number) => Q.enqueueAnalysis.length >= 2 ? Q.enqueueAnalysis(db, id) : Q.enqueueAnalysis(id);
const requeue = () => Q.requeuePendingSessions(db);
const { runSessionSync } = await import("../backend/src/sync/sync-operation.js");
const tick = (ms = 20) => new Promise((r) => setTimeout(r, ms));
let gates: any[] = [];
const hold = () => { gates = []; ag.impl = (t: string) => new Promise((res, rej) => { ag.active++; ag.max = Math.max(ag.max, ag.active); gates.push({ t, res: () => { ag.active--; res(analysisResult); }, rej: (e: any) => { ag.active--; rej(e); } }); }); };
const drain = async () => { for (let i = 0; i < 15; i++) { gates.splice(0).forEach((g) => g.res()); await tick(5); } };
const up = async (pid: number, t: string) => (await (await app.request(`/api/patients/${pid}/sessions`, { method: "POST", body: sessionForm("s.txt", t) })).json()) as any;
const st = (id: number) => db.prepare("SELECT status, error_message e, deleted_at d, results_json r FROM sessions WHERE id=?").get(id) as any;
const pend = (pid: number, t: string) => D.createPendingSession(db, pid, t, "Single", "2026-11-01").id;
const fail = (pid: number, t: string) => { const i = pend(pid, t); D.failSession(db, i, "x"); return i; };
const retry = (id: number) => app.request(`/api/sessions/${id}/retry`, { method: "POST" });
let n = 0; const pat = async () => (await createPatient(app, "P" + ++n)).id as number;
let seq = 0; const inbox = (t: string) => { const e = "pe" + ++seq; D.createSyncedSession(db, { calendarEventId: e, eventTitle: "T", scheduledStart: "2026-11-10T09:00:00.000Z", scheduledEnd: "2026-11-10T09:50:00.000Z", sessionDate: "2026-11-10", transcript: t, contentHash: e }); return (db.prepare("SELECT id FROM sessions WHERE calendar_event_id=?").get(e) as any).id; };
beforeEach(() => { ag.calls.length = 0; ag.active = 0; ag.max = 0; ag.impl = async () => analysisResult; db.exec("DELETE FROM sessions"); });
afterEach(async () => { cleanup(); vi.useRealTimers(); await drain(); });

describe("backend", () => {
  it("P1 mixed upload+assign+retry+sync storm: serial, once each", async () => {
    const p = await pat(); hold(); const f = fail(p, "retry"); const ib = inbox("inbox"); const left = pend(p, "left");
    const u = await Promise.all([up(p, "u1"), up(p, "u2")]);
    await app.request(`/api/sessions/${ib}/assign`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ patient_id: p }) });
    const rs = await Promise.all([retry(f), retry(f), retry(f)]);
    await Promise.all(["manual", "timer", "startup"].map((t) => runSessionSync({ trigger: t as any })));
    requeue(); requeue();
    for (let i = 0; i < 15; i++) { gates.splice(0).forEach((g) => g.res()); await runSessionSync({ trigger: "timer" }); await tick(5); }
    expect(rs.map((r) => r.status).sort()).toEqual([200, 409, 409]);
    expect(ag.max).toBe(1); expect([...ag.calls].sort()).toEqual(["inbox", "left", "retry", "u1", "u2"]);
    for (const id of [f, ib, left, u[0].id, u[1].id]) expect(st(id).status).toBe("complete");
  });
  it("P2 sync during in-flight analysis does not re-run it", async () => {
    const p = await pat(); hold(); const s = await up(p, "x"); await tick(); await runSessionSync({ trigger: "timer" }); await drain(); await tick(); expect(ag.calls).toEqual(["x"]); expect(st(s.id).status).toBe("complete");
  });
  it("P3 deleted while queued / running leaves tombstones, queue goes on", async () => {
    const p = await pat(); hold(); const a = await up(p, "a"), b = await up(p, "b"), c = await up(p, "c"); await tick();
    await app.request(`/api/sessions/${a.id}`, { method: "DELETE" }); await app.request(`/api/sessions/${b.id}`, { method: "DELETE" }); await drain();
    expect(ag.calls).toEqual(["a", "c"]); expect(st(a.id).d).toBeTruthy(); expect(st(a.id).r).toBeNull(); expect(st(c.id).status).toBe("complete");
  });
  it("P4 analyze rejects (Error, non-Error, sync throw): queue continues", async () => {
    const p = await pat(); ag.impl = (t: string) => { if (t === "e") return Promise.reject(new Error("bad")); if (t === "s") return Promise.reject("str"); if (t === "y") throw new Error("sync"); return Promise.resolve(analysisResult); };
    const r = []; for (const t of ["e", "s", "y", "ok"]) r.push(await up(p, t)); await tick(50);
    expect(r.map((x) => st(x.id).status)).toEqual(["failed", "failed", "failed", "complete"]);
  });
  it("P5 storing the outcome itself throws (DB error): queue continues, next sync recovers", async () => {
    const p = await pat(); hold(); const a = await up(p, "dberr"), b = await up(p, "after");
    db.exec(`CREATE TRIGGER t BEFORE UPDATE ON sessions WHEN OLD.id=${a.id} BEGIN SELECT RAISE(ABORT,'disk'); END`);
    await drain(); db.exec("DROP TRIGGER t"); expect(st(a.id).status).toBe("pending"); expect(st(b.id).status).toBe("complete");
    await runSessionSync({ trigger: "timer" }); await drain(); expect(st(a.id).status).toBe("complete");
  });
  it("P6 one undecryptable pending row does not stop the others being recovered by sync", async () => {
    const p = await pat(); hold(); const bad = pend(p, "bad"), ok = pend(p, "ok"); db.prepare("UPDATE sessions SET transcript='garbage' WHERE id=?").run(bad);
    let threw = ""; try { requeue(); } catch (e: any) { threw = e.message; } await runSessionSync({ trigger: "timer" }); await drain();
    console.log(IMPL, "P6 requeue threw:", threw || "no", "ok status", st(ok).status); expect(threw).toBe(""); expect(st(ok).status).toBe("complete");
  });
  it("P7 enqueueing a non-pending session on an idle queue does not kill it", async () => {
    const p = await pat(); const c = pend(p, "c"); D.completeSession(db, c, JSON.stringify(analysisResult)); enq(c); await tick();
    const s = await up(p, "later"); await tick(60); expect(st(s.id).status).toBe("complete");
  });
  it("P8 no-patient failed row: retry 409; deleted: 404; unknown/NaN: 404", async () => {
    const ib = inbox("i"); db.prepare("UPDATE sessions SET status='failed' WHERE id=?").run(ib); expect((await retry(ib)).status).toBe(409); expect((await app.request("/api/sessions/abc/retry", { method: "POST" })).status).toBe(404);
    expect(enq(inbox("z"))).toMatchObject({ ok: false });
  });
});

const sum = (status: string) => ({ id: 1, session_date: "2026-11-01", status, created_at: "2026-11-01 10:00:00", short: null });
const api: any = {}; 
function stub() { Object.assign(api, { list: () => Response.json([sum(api.status)]), detail: () => Response.json({ ...sum(api.status), patient_id: 1, source: "manual_upload", therapy_type: "Single", ...(api.status === "complete" ? analysisResult : {}), ...(api.status === "failed" ? { error_message: "boom" } : {}) }), retry: () => Response.json({ id: 1, status: "pending" }), upload: () => Response.json({ id: 1 }), status: "pending", log: [] });
  vi.stubGlobal("fetch", async (i: any, init?: any) => { const u = String(i), m = init?.method ?? "GET"; api.log.push(m + " " + u);
    if (m === "POST" && /retry/.test(u)) return api.retry(); if (m === "POST") return api.upload(); if (u === "/api/patients/1") return Response.json({ id: 1, name: "Ada", notes: null, therapy_type: "Single", created_at: "x", clinical_profile: null, clinical_profile_updated_at: null }); if (/sessions$/.test(u)) return api.list(); return api.detail(); }); }
const PD = () => render(<PatientDetail {...({ patientId: 1, onBack() {}, onSelectSession() {}, onViewProfile() {}, onSessionUploaded() {} } as any)} />);
const SD = () => render(<SessionDetail sessionId={1} onBack={() => {}} onDeleted={() => {}} />);
const fake = () => vi.useFakeTimers({ toFake: ["setInterval", "clearInterval", "setTimeout", "clearTimeout"] });
const adv = (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms); });
const file = () => fireEvent.change(screen.getByLabelText(/Upload session/), { target: { files: [new File(["x"], "s.txt")] } });
describe("ui", () => {
  beforeEach(() => stub());
  it("U1 patient page pending -> complete with no reload (30 s)", async () => { fake(); PD(); await adv(1); expect(screen.getByText("Pending")).toBeTruthy(); api.status = "complete"; await adv(30000); expect(screen.queryByText("Complete")).toBeTruthy(); });
  it("U2 session page pending -> complete with no reload (30 s)", async () => { fake(); SD(); await adv(1); expect(screen.getByText(/Analysis in progress/)).toBeTruthy(); api.status = "complete"; await adv(30000); expect(screen.queryByText(/Analysis in progress/)).toBeNull(); });
  it("U3 no Uploading… text while the upload request is in flight", async () => { let go: any; api.upload = () => new Promise((r) => { go = () => r(Response.json({ id: 1 })); }); PD(); await screen.findByText("Pending"); file(); await act(() => tick(10) as any); const seen = !!screen.queryByText(/Uploading/); go(); await screen.findByText(/Uploaded!/); expect(seen).toBe(false); });
  for (const [nm, r] of [["network error", () => { throw new TypeError("Failed to fetch"); }], ["500 JSON", () => Response.json({ error: "x" }, { status: 500 })]] as const)
    for (const [pg, R] of [["patient", PD], ["session", SD]] as const)
      it(`U4 poll ${nm} on ${pg} page: page survives, no unhandled rejection, recovers`, async () => { const un: any[] = []; const h = (e: any) => un.push(String(e)); const prev = process.listeners("unhandledRejection"); process.removeAllListeners("unhandledRejection"); process.on("unhandledRejection", h);
        vi.spyOn(console, "error").mockImplementation(() => {});
        let err = ""; try { fake(); R(); await adv(1); const L = api.list, T = api.detail; api.list = r as any; api.detail = r as any; await adv(11000); vi.useRealTimers(); await tick(20); fake(); api.list = L; api.detail = T; api.status = "complete"; await adv(1); } catch (e: any) { err = e.message.slice(0, 120); }
        vi.useRealTimers(); await tick(20); process.removeAllListeners("unhandledRejection"); prev.forEach((p) => process.on("unhandledRejection", p as any));
        const blank = document.body.textContent === ""; const polls = api.log.length; console.log(IMPL, "U4", nm, pg, { unhandled: un.length, err, blank, polls }); expect({ un: un.length, err, blank }).toEqual({ un: 0, err: "", blank: false }); });
  it("U5 double-click Retry: no error shown after a retry that worked", async () => { api.status = "failed"; let k = 0; api.retry = async () => { await tick(5); if (k++) return Response.json({ error: "Only failed sessions can be retried" }, { status: 409 }); api.status = "pending"; return Response.json({ id: 1, status: "pending" }); };
    PD(); const b = await screen.findByRole("button", { name: "Retry" }); fireEvent.click(b); fireEvent.click(b); await screen.findByText("Pending"); await act(() => tick(40) as any); const a = screen.queryByRole("alert")?.textContent ?? null; console.log(IMPL, "U5 retry posts", k, "alert", a); expect(a).toBeNull(); });
  it("U6 upload stored but list refresh fails: no 'Upload failed'", async () => { PD(); await screen.findByText("Pending"); api.list = () => { throw new TypeError("x"); }; file(); await screen.findByText(/Uploaded!/); await act(() => tick(20) as any); expect(screen.queryByText("Upload failed")).toBeNull(); });
  it("U7 confirmation is announced (role=status)", async () => { PD(); await screen.findByText("Pending"); file(); expect((await screen.findByText(/Uploaded!/)).closest('[role="status"]')).toBeTruthy(); });
  it("U8 Retry on the session page of a failed session", async () => { api.status = "failed"; SD(); await screen.findByRole("alert"); expect(screen.queryByRole("button", { name: "Retry" })).toBeTruthy(); });
});
