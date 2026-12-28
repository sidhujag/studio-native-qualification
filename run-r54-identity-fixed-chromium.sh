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
    for ch in p["changes"]:
        a,b=map(str.encode,ch[:2]);n=ch[2] if len(ch)>2 else 1;assert raw.count(a)==n;raw=raw.replace(a,b,n)
    assert hashlib.sha256(raw).hexdigest()==p["posthash"]
    path.write_bytes(raw);print("DIAGNOSTIC_PATCH",path,oid,hashlib.sha256(raw).hexdigest(),flush=True)
PY
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "portal/participants.css portal/participants.js portal/team-board.css portal/ui.js tests/cloud_portal.cjs tests/participants.cjs tests/support/draft_reader.cjs"
set +e
node --test --test-name-pattern='distinct displayed shared names|stay distinct in enlarged choices|reordered names stay distinct|surname combinations|compound surname|long single word|overlapping surnames|Participant composer · new post during audience' tests/participants.cjs
p=$?
node --test --test-name-pattern='distinct displayed shared names|stay distinct in enlarged choices|reordered names stay distinct|surname combinations|compound surname|long single word|overlapping surnames|Team masthead · (the whole Home touch target|native text sizing|the last letter)' tests/cloud_portal.cjs
r=$?
test $p = 0 && test $r = 0
