#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 257c493de2264230a0e27077594c6bcfc16d32e4
test "$(git rev-parse 'HEAD^{tree}')" = 485ac11ffd60e513ff6ce9ab7f4b59f12b0fa674
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
set +e
status=0

set -e
python3 - <<'PY'
import json,hashlib,os
from pathlib import Path
p=json.loads(Path(os.environ["WORK"]+"/patch.json").read_text());path=Path(p["path"]);raw=path.read_bytes()
oid=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
assert oid==p["preimages"]["R52"],oid
for a,b in p["changes"]:
    a,b=a.encode(),b.encode();assert raw.count(a)==1, path;raw=raw.replace(a,b,1)
path.write_bytes(raw)
print("DIAGNOSTIC_PATCH",path,oid,hashlib.sha256(raw).hexdigest(),flush=True)
PY
test "$(git diff --name-only)" = tests/cloud_portal.cjs
set +e
node --test --test-name-pattern='Team Work · full history and Back to Team|Team Work · landscape shows the blocker and owner|Team Work · failed poll during page 3 then changed scope|Team Work · Tab to Retry during automatic recovery of page 15|Team Work · resize before Next receives the scroll event' tests/cloud_portal.cjs
rc=$?; echo "INSTRUMENTED_EXIT $rc"; test "$rc" = 0 || status=1
exit "$status"
