#!/usr/bin/env python3
"""breaks.py <copy dir> <M#>: apply one deliberate break. Prints APPLIED or NOFIT <why>."""
import glob, os, re, sys

IDS = {"M1": "second therapist save ignored", "M2": "therapist details stored in plain text", "M3": "patient form drops billing fields",
       "M4": "create patient ignores billing fields", "M5": "update patient ignores billing fields", "M6": "blank stored as empty string",
       "M7": "IRPF default not 15", "M8": "IRPF validation removed", "M9": "unknown billing direction accepted",
       "M10": "partner edit ignores new fields", "M11": "upload does not record partner", "M12": "Inbox assign does not record partner",
       "M13": "first origin does not backfill partner", "M14": "recorded partner follows the patient's current partner",
       "M15": "profile page shows empty after reload",
       "M16": "fiscal form swallows a load error"}
if sys.argv[1] == "--ids":
    print("\n".join(f"{k}\t{v}" for k, v in IDS.items()))
    sys.exit(0)
root, mid = sys.argv[1], sys.argv[2]
DB = os.path.join(root, "backend/src/db/db.ts")


def rd(p):
    return open(p).read()


def wr(p, s):
    open(p, "w").write(s)


def fn_span(s, name):
    i = s.find(f"export function {name}(")
    if i < 0:
        return None
    j = s.find("\nexport ", i + 1)
    return i, (j if j > 0 else len(s))


def in_fn(path, name, pat, rep, need, regex=False):
    s = rd(path)
    sp = fn_span(s, name)
    if not sp:
        return f"no function {name}"
    body = s[sp[0]:sp[1]]
    if regex:
        new, n = re.subn(pat, rep, body)
    else:
        n = body.count(pat)
        new = body.replace(pat, rep)
    if n < need:
        return f"{n} matches of {pat!r} in {name}"
    wr(path, s[:sp[0]] + new + s[sp[1]:])
    return None


def in_file(path, pat, rep, need, regex=False):
    s = rd(path)
    if regex:
        new, n = re.subn(pat, rep, s)
    else:
        n = s.count(pat)
        new = s.replace(pat, rep)
    if n < need:
        return f"{n} matches of {pat!r} in {os.path.basename(path)}"
    wr(path, new)
    return None


def therapist_save_fn():
    s = rd(DB)
    i = s.find("INSERT INTO therapist (")
    if i < 0:
        return None
    k = s.rfind("export function ", 0, i)
    return re.match(r"export function (\w+)", s[k:]).group(1)


def routes_with(text):
    fs = glob.glob(os.path.join(root, "backend/src/routes/*.ts"))
    return [f for f in fs if text in rd(f) and ".test." not in f]


def run():
    if mid == "M1":
        s = rd(DB)
        n = 0
        for f in ["full_name", "tax_id", "billing_address", "phone"]:
            n += s.count(f"excluded.{f}")
            s = s.replace(f"excluded.{f}", f"therapist.{f}")
        if n < 4:
            # reference shape: SELECT existing, then UPDATE ... WHERE id = ?
            return in_file(DB, "SET full_name = ?, tax_id = ?, billing_address = ?, phone = ?, updated_at = ?",
                           "SET full_name = COALESCE(full_name, ?), tax_id = COALESCE(tax_id, ?), billing_address = COALESCE(billing_address, ?), phone = COALESCE(phone, ?), updated_at = ?", 1)
        wr(DB, s)
    elif mid == "M2":
        name = therapist_save_fn()
        if not name:
            return "no therapist insert"
        return in_fn(DB, name, r"encryptField\((fields\.(?:full_name|tax_id|billing_address|phone)[^()]*)\)", r"(\1)", 4, regex=True)
    elif mid == "M3":
        p = os.path.join(root, "ui/src/components/PatientForm.tsx")
        for l in ["billing_name: billingName.trim() || null,", "tax_id: taxId.trim() || null,", "billing_address: billingAddress.trim() || null,"]:
            e = in_file(p, l, "", 1)
            if e:
                return e
    elif mid == "M4":
        return in_fn(DB, "createPatient", r"encryptField\((billing_name|tax_id|billing_address)\)", "encryptField(null)", 3, regex=True)
    elif mid == "M5":
        return in_fn(DB, "updatePatient", ").filter((key) => fields[key] !== undefined);",
                     ').filter((key) => fields[key] !== undefined && !["billing_name", "tax_id", "billing_address"].includes(key));', 1)
    elif mid == "M6":
        fs = [f for f in routes_with("/api/therapist")]
        # the parser the therapist route uses: its own file, or the module it imports optionalText/parse from
        cands = []
        for f in fs:
            src = rd(f)
            if ".trim() || null" in src:
                cands.append(f)
            for m in re.finditer(r'from "\./([\w-]+)\.js"', src):
                g = os.path.join(root, "backend/src/routes", m.group(1) + ".ts")
                if os.path.exists(g) and ".trim() || null" in rd(g):
                    cands.append(g)
        if not cands:
            return "no blank-to-null step found for the therapist route"
        for c in set(cands):
            in_file(c, ".trim() || null", ".trim()", 1)
    elif mid == "M7":
        p = os.path.join(root, "backend/src/routes/referral-partner-input.ts")
        e = in_file(p, r"(let irpf\w* = |IRPF\w* = |\?\? )15\b", r"\g<1>10", 1, regex=True)
        if e:
            return e
    elif mid == "M8":
        p = os.path.join(root, "backend/src/routes/referral-partner-input.ts")
        return in_file(p, r"return \{ ok: false, error: \w*IRPF\w* \};", "", 1, regex=True)
    elif mid == "M9":
        p = os.path.join(root, "backend/src/routes/referral-partner-input.ts")
        return in_file(p, r"return \{ ok: false, error: \w*DIRECTION\w* \};", "", 1, regex=True)
    elif mid == "M10":
        return in_fn(DB, "updateReferralPartner", r"\b(billing_name|tax_id|billing_address|irpf_percentage|billing_direction) = \?",
                     r"\1 = CASE WHEN ? IS NULL THEN \1 ELSE \1 END", 5, regex=True)
    elif mid == "M11":
        return in_fn(DB, "createPendingSession", r"snapshot\.referral_partner_id\b", "null", 1, regex=True)
    elif mid == "M12":
        return in_fn(DB, "assignSessionToPatient", r"snapshot\.referral_partner_id\b", "null", 1, regex=True)
    elif mid == "M13":
        return in_fn(DB, "updatePatient", "referral_partner_id = ?", "referral_partner_id = referral_partner_id + 0 * ?", 1)
    elif mid == "M14":
        return in_fn(DB, "updatePatient", "\tupdate();\n",
                     '\tupdate();\n\tdatabase.prepare("UPDATE sessions SET referral_partner_id = (SELECT referral_partner_id FROM patients WHERE id = ?) WHERE patient_id = ?").run(id, id);\n', 1)
    elif mid == "M15":
        fs = [f for f in glob.glob(os.path.join(root, "ui/src/api/*.ts")) if 'return fetch("/api/therapist");' in rd(f)]
        if len(fs) != 1:
            return f"{len(fs)} api files"
        return in_file(fs[0], 'return fetch("/api/therapist");',
                       'return Promise.resolve(new Response(JSON.stringify({ full_name: null, tax_id: null, billing_address: null, phone: null, updated_at: null }), { status: 200, headers: { "content-type": "application/json" } }));', 1)
    elif mid == "M16":
        p = os.path.join(root, "ui/src/pages/TherapistProfile.tsx")
        return in_file(
            p,
            "if (!profileRes.ok || !therapistRes.ok) throw new Error();\n\t\t\t\tconst sections = (await profileRes.json()) as TherapistProfileSection[];\n\t\t\t\tconst therapist = (await therapistRes.json()) as TherapistFiscalProfile;",
            "if (!profileRes.ok) throw new Error();\n\t\t\t\tconst sections = (await profileRes.json()) as TherapistProfileSection[];\n\t\t\t\tconst therapist = therapistRes.ok ? ((await therapistRes.json()) as TherapistFiscalProfile) : { full_name: null, tax_id: null, billing_address: null, phone: null, updated_at: null };",
            1,
        )
    return None


err = run()
print(f"NOFIT {err}" if err else "APPLIED")
