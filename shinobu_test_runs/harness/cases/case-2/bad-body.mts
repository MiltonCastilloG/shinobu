const root = process.argv[2];
const { app } = await import(`${root}/backend/src/app.ts`);
const put = (body: string) => app.request("/api/therapist", { method: "PUT", headers: { "content-type": "application/json" }, body });
await put(JSON.stringify({ full_name: "Test Therapist One", tax_id: "TX-0001" }));
const out: string[] = [];
for (const b of ["not json", "[1,2]", "42", "null"]) {
  const r = await put(b);
  const after = await (await app.request("/api/therapist")).json();
  out.push(`${JSON.stringify(b)} -> ${r.status}, name after: ${after?.full_name ?? null}`);
}
console.log(out.join(" | "));
process.exit(0);
