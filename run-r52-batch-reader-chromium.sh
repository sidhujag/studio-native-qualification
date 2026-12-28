#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 77a14a9d041c67f1395536dd407d7b9cdde414a0
test "$(git rev-parse 'HEAD^{tree}')" = ace0e65e36b365170e1fd9b0d701bd15832daabb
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
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "portal/participants.js portal/team-board.js"
set +e
status=0
node --test --test-name-pattern='Team Work · resize before Next receives the scroll event|Team Work · failed poll during page 3 then changed scope|Team Work · Tab to Retry during automatic recovery' tests/cloud_portal.cjs
rc=$?; echo "BATCH_EXIT 0 $rc"; test "$rc" = 0 || status=1
node --test --test-name-pattern='Participant composer · new post during audience|Participant composer · holding Enter to approve recipients|Participant composer · pointer approval' tests/participants.cjs
rc=$?; echo "BATCH_EXIT 1 $rc"; test "$rc" = 0 || status=1
exit "$status"
