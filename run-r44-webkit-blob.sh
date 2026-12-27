#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c2045bee0b808556327184e13e85c7b7cf9fc62e
test "$(git rev-parse 'HEAD^{tree}')" = f59c4813657ac550bc57b1d7387b9d1400c463d6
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
case "$MODE" in
  profile)
    node --test --test-name-pattern='Profile actions|Chats profile|automatic Profile|Short channel thread.*keyboard focus outline|Chats rail.*Down during search' tests/cloud_portal.cjs
    ;;
  shared)
    node --test --test-name-pattern='Shared Links · keyboard paging after resize at 320 (Space with refresh|Enter with refresh and remove)' tests/cloud_portal.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
