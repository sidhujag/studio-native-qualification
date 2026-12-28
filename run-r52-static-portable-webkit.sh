#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 257c493de2264230a0e27077594c6bcfc16d32e4
test "$(git rev-parse 'HEAD^{tree}')" = 485ac11ffd60e513ff6ce9ab7f4b59f12b0fa674
test -z "$(git status --porcelain)"
node <<'JS'
const {webkit}=require("playwright-core");
(async()=>{
  const b=await webkit.launch();
  console.log("WEBKIT_VERSION",b.version());
  let passed=false;
  for(const offline of [true,false]){
    const p=await b.newPage({offline,ignoreHTTPSErrors:true,serviceWorkers:"block"});
    let hits=0;
    await p.route("**/*",r=>{hits++;return r.fulfill({status:200,contentType:"text/html",body:"<title>Fixture only</title>"});});
    try{
      await p.goto("https://studio.example.invalid/");
      const title=await p.title();
      console.log("WEBKIT_INTERCEPT_SMOKE",JSON.stringify({offline,hits,title}));
      if(!offline&&hits===1&&title==="Fixture only")passed=true;
    }catch(e){console.log("WEBKIT_INTERCEPT_SMOKE",JSON.stringify({offline,hits,error:e.message}));}
    await p.close();
  }
  await b.close();
  if(!passed)throw Error("Fixture intercept unavailable; no mounted product claim");
})().catch(e=>{console.error(e);process.exit(1)});
JS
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
