#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = cbf31aee5e1c1739275666759b03ff3c872d5f6b
test "$(git rev-parse 'HEAD^{tree}')" = 5da282d577806ee3ddb6e38327a3f43c43571e6a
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
    for ch in p["changes"]:
        a,b=map(str.encode,ch[:2]);n=ch[2] if len(ch)>2 else 1;assert raw.count(a)==n;raw=raw.replace(a,b,n)
    assert raw.count(b"Independent chooser settled reading before return")==1
    path.write_bytes(raw);print("DIAGNOSTIC_PATCH",path,oid,hashlib.sha256(raw).hexdigest(),flush=True)
PY
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "tests/apps_shell.cjs"
node --test --test-name-pattern='Apps chooser · reading an earlier result survives a return to the same narrow layout|Independent chooser settled reading before return' tests/apps_shell.cjs
