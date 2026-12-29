#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 48b7a63fba51f404a98b5c5fe9e10f60e0bec245
test "$(git rev-parse 'HEAD^{tree}')" = c20e9cc9124a99a32c47c3f3d16d380543fb2a4a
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
node --test --test-name-pattern='R66 independent (initial Apps|older chat|retained participant|sibling group|retained cursor boundary|frozen returning|Guest mast boundary)|App preference refresh during press · participant mouse unchanged' tests/apps_shell.cjs
