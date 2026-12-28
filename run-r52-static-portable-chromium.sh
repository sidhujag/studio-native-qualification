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
python3 - <<'PY'
import json, hashlib, os, subprocess
from pathlib import Path
for p in json.loads(Path(os.environ["WORK"]+"/static-portable.json").read_text()):
    path=Path(p["path"]);raw=path.read_bytes()
    oid=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    assert oid==p["preimage"], (path,oid)
    for a,b in p["changes"]:
        a,b=a.encode(),b.encode()
        assert raw.count(a)==1, path
        raw=raw.replace(a,b,1)
    path.write_bytes(raw)
    print("DIAGNOSTIC_PATCH",path,oid,hashlib.sha256(raw).hexdigest(),flush=True)
assert sorted(subprocess.check_output(["git","diff","--name-only"],text=True).splitlines())==["tests/participants.cjs","tests/rail_shortcut_text_static.cjs"]
PY
node --test --test-name-pattern='Pass53 passive participant page · native current indicator|Rail shortcuts' tests/participants.cjs tests/rail_shortcut_text_static.cjs
