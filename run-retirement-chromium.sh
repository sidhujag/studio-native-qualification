#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = bbbbb4b048fbd27a39921a45e505c2ebd6dd6211
test "$(git rev-parse 'HEAD^{tree}')" = b83d2ff3f271868da2398b4adcdb72c5c0b09830
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
python3 - <<'PY'
import json, hashlib, pathlib, os, subprocess
from pathlib import Path
p=json.loads(Path(os.environ["WORK"]+"/retirement.json").read_text())
for kind in ["test"]+(["fix"] if os.environ["MODE"]=="fixed" else []):
    item=p[kind]; path=Path(item["path"]); raw=path.read_bytes()
    oid=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    assert oid==item["preimage"], (path,oid)
    old=item["pre"].encode(); new=item["post"].encode()
    assert raw.count(old)==1, path
    result=raw.replace(old,new,1); path.write_bytes(result)
    print("DIAGNOSTIC_PATCH",kind,path,oid,hashlib.sha256(result).hexdigest(),flush=True)
assert sorted(subprocess.check_output(["git","diff","--name-only"],text=True).splitlines())==sorted(["tests/cloud_portal.cjs"]+(["portal/worklog.js"] if os.environ["MODE"]=="fixed" else []))
PY
node --test --test-name-pattern='Member retirement · explicit owner confirmation and exact lost receipt recovery' tests/cloud_portal.cjs
