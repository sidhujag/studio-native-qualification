#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4f7a25842855b42937cbdedb1fd818ab0a9123c1
test "$(git rev-parse 'HEAD^{tree}')" = 78fd14961fd1e6f6d9624e18b0505ef914ea445c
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
    node --test --test-name-pattern='Shared Links' tests/cloud_portal.cjs
    ;;
  workflows)
    node --test --test-name-pattern='Knowledge · Down|Short channel thread · center|Message menu · the first reply|Chats rail.*Down during search' tests/cloud_portal.cjs
    node --test --test-name-pattern='Participant composer · (last name keeps its accents|a quick jump|prompt actions leave)' tests/participants.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
