#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = f60a92faac5f7fa3f7839724fc18382cd9e312f0
test "$(git rev-parse 'HEAD^{tree}')" = 8c531c041d800019c244da6736b6a8a9580b8d45
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
python3 - <<'PY'
import json,hashlib,os
from pathlib import Path
for p in json.loads(Path(os.environ["WORK"]+"/patch.json").read_text()):
    path=Path(p["path"]);raw=path.read_bytes()
    oid=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest();assert oid==p["preimage"],oid
    for a,b in p["changes"]:
        a,b=a.encode(),b.encode();assert raw.count(a)==1;raw=raw.replace(a,b,1)
    assert hashlib.sha256(raw).hexdigest()==p["posthash"]
    path.write_bytes(raw);print("DIAGNOSTIC_PATCH",path,oid,hashlib.sha256(raw).hexdigest(),flush=True)
PY
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "portal/participants.css portal/participants.js tests/participants.cjs"
node --test --test-name-pattern='Participant composer · (new post during|prompt actions|last name|Home and End|text zoom|a newly clipped audience|membership|rotation during|a confirmed audience|a held mention)|Participant thread · keep Back|Implicit participant mention ·|A mention follows' tests/participants.cjs
