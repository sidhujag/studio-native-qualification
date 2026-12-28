#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = bbbbb4b048fbd27a39921a45e505c2ebd6dd6211
test "$(git rev-parse 'HEAD^{tree}')" = b83d2ff3f271868da2398b4adcdb72c5c0b09830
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
