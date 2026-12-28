#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c4dc3ead99bd9e3d10fbd767b3f209ef6146725f
test "$(git rev-parse 'HEAD^{tree}')" = 1cf5bd4cc105408afedcf89b1535455c6d6316e1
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
set +e
status=0
for rep in 1 2 3; do
 echo "UNINSTRUMENTED_REPEAT $rep"
 node --test --test-name-pattern='Team Work · failed poll during page 3 then changed scope at 320' tests/cloud_portal.cjs
 rc=$?; echo "UNINSTRUMENTED_EXIT $rep $rc"; test "$rc" = 0 || status=1
done
set -e
python3 - <<'PY'
import json,hashlib,os
from pathlib import Path
p=json.loads(Path(os.environ["WORK"]+"/patch.json").read_text());path=Path(p["path"]);raw=path.read_bytes()
oid=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
assert oid==p["preimages"]["c4dc"],oid
for a,b in p["changes"]:
    a,b=a.encode(),b.encode();assert raw.count(a)==1, path;raw=raw.replace(a,b,1)
path.write_bytes(raw)
print("DIAGNOSTIC_PATCH",path,oid,hashlib.sha256(raw).hexdigest(),flush=True)
PY
test "$(git diff --name-only)" = tests/cloud_portal.cjs
set +e
node --test --test-name-pattern='Team Work · full history and Back to Team|Team Work · landscape shows the blocker and owner|Team Work · failed poll during page 3 then changed scope|Team Work · Tab to Retry during automatic recovery of page 15|Team Work · resize before Next receives the scroll event' tests/cloud_portal.cjs
rc=$?; echo "INSTRUMENTED_EXIT $rc"; test "$rc" = 0 || status=1
exit "$status"
