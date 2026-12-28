#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = fafdb5861ee364a10c732ac44dc564fa1ddef5dc
test "$(git rev-parse 'HEAD^{tree}')" = 5ce2f799162d80a7356e9987370439a614fe85e6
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
test "$(git diff --name-only | tr '\n' ' ' | sed 's/ $//')" = "portal/apps.js portal/team-board.css tests/apps_shell.cjs tests/cloud_portal.cjs"
set +e
node --test --test-name-pattern='app preference keeps actual newer focus|An enabled app conflict retains only the current newer control|A participant membership change retires a late form|preference.*newer' tests/apps_shell.cjs
app_result=$?
node --test --test-name-pattern='Team masthead ·|Team Work ·|Team Work board' tests/cloud_portal.cjs
team_result=$?
set -e
printf 'FAF_RESIDUAL_RESULTS app=%s team=%s\n' "$app_result" "$team_result"
test "$app_result" = 0 && test "$team_result" = 0
