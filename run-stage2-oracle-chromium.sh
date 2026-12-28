#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 8e8ce22edb420d302c2949d93e32a182a41cf72f
test "$(git rev-parse 'HEAD^{tree}')" = 8198dd69ac319c810647f2248a8a2eb82640a423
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
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "tests/cloud_portal.cjs tests/participants.cjs"
set +e
status=0
node --test --test-name-pattern='Team Work · decision, blocker, ownership and task in the first view' tests/cloud_portal.cjs
rc=$?; echo "BATCH_EXIT 0 $rc"; test "$rc" = 0 || status=1
node --test --test-name-pattern='A mention follows the current caret in either direction|Implicit participant mention · current caret and native key intent' tests/participants.cjs
rc=$?; echo "BATCH_EXIT 1 $rc"; test "$rc" = 0 || status=1
exit "$status"
