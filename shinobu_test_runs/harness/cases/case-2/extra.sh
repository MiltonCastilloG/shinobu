#!/usr/bin/env bash
# extra.sh <arm copy> <base copy> <data dir>: P7/P9 migration of a base-built database, and the malformed-body check.
arm=$1; base=$2; data=$3; C=$(dirname "$0"); K=$(printf 'ab%.0s' {1..32})
if [ ! -f "$data/old.db" ]; then (cd "$base/backend" && JUNG_DB_PATH=$data/old.db DB_ENCRYPTION_KEY=$K ./node_modules/.bin/tsx $C/build-old.mts "$base" >/dev/null 2>&1); fi
db=$data/old-$(basename "$arm").db; cp "$data/old.db" "$db"
m=$(cd "$arm/backend" && JUNG_DB_PATH=$db DB_ENCRYPTION_KEY=$K ./node_modules/.bin/tsx $C/read-new.mts "$arm" 2>&1 | tail -1)
python3 - "$m" <<'P'
import json,sys
try:
    d=json.loads(sys.argv[1]); p=d["partner"][0]; pt=d["patient"]; s=d["sessions"]
    ok = p["irpf"]==15 and p["dir"]=="partner_collects" and pt["bn"] is None and pt["tax"] is None and all(x["referral_partner_id"] is None and x["fee_cents"]==5000 and x["referral_percentage"]==25 for x in s) and not d["fk"]
    print("P7/P9 migration of a base-built database:", "pass" if ok else "FAIL "+sys.argv[1][:300])
except Exception as e:
    print("P7/P9 migration: FAIL", sys.argv[1][:300])
P
b=$(cd "$arm/backend" && JUNG_DB_PATH=:memory: DB_ENCRYPTION_KEY=$K OPENROUTER_API_KEY=x JUNG_BACKUPS_DIR=$(mktemp -d) GOOGLE_OAUTH_CLIENT_ID=x GOOGLE_OAUTH_CLIENT_SECRET=x ./node_modules/.bin/tsx $C/bad-body.mts "$arm" 2>&1 | tail -1)
echo "malformed PUT /api/therapist body (not scored): $b"
