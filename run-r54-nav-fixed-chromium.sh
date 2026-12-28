#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4b1a1acb273e09830925d145cddd7b37397b526e
test "$(git rev-parse 'HEAD^{tree}')" = f49fd02c88b003a07e7cb07753671a5d401fe233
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
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "portal/style.css portal/team-board.js tests/cloud_portal.cjs"
node --test --test-name-pattern='Team Work · (Ready jump destination|ready task shortcut|landscape)|Task sidebar · Back to Tasks|Pass27 task linkage coarse touch|Resources · passive selector reader context .*server newer focus' tests/cloud_portal.cjs
