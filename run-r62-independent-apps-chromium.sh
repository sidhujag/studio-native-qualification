#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4c3a98319a594e0b928a133bd4482414c708c586
test "$(git rev-parse 'HEAD^{tree}')" = 6b1e54d49d35d7faa1b80f1046f91d3cec0287f2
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
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()==p["postoid"]
    path.write_bytes(raw);print("DIAGNOSTIC_PATCH",path,oid,hashlib.sha256(raw).hexdigest(),flush=True)
PY
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "tests/apps_shell.cjs"
node --test --test-name-pattern='R62 independent (initial Apps|older chat|retained participant|sibling group)' tests/apps_shell.cjs
