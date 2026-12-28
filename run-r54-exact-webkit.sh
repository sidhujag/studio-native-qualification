#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4b1a1acb273e09830925d145cddd7b37397b526e
test "$(git rev-parse 'HEAD^{tree}')" = f49fd02c88b003a07e7cb07753671a5d401fe233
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
  profile) node --test --test-name-pattern='Profile actions ·|Profile archive · a repeat tap|Work return ·|Team Work · (full history|delayed Back|Back keeps)' tests/cloud_portal.cjs ;;
  reader) node --test --test-name-pattern='Team Work · (resize before Next|landscape)|Team reader · stacking lanes|Team Work · a long department|Thread continuity ·' tests/cloud_portal.cjs ;;
  photo) node --test --test-name-pattern='Chats profile ·|Owner composer · Preview|Team tasks · (growing a photo|Preview access)|Chats · approving members from Apps|Chats · a changed audience' tests/cloud_portal.cjs ;;
  participants) node --test --test-name-pattern='Participant composer · (new post during|prompt actions|last name|Home and End|text zoom|a newly clipped audience|membership|rotation during|a confirmed audience|a held mention)|Participant thread · keep Back|Implicit participant mention ·|A mention follows' tests/participants.cjs ;;
  voice) node --test --test-name-pattern='Live call keyboard ·|Independent voice ·|Private call (status|interruption)|Private calls can cross|Owner composer · implicit mention follows native caret' tests/cloud_portal.cjs ;;
  resources) node --test --test-name-pattern='Member retirement ·|Shared resources|Retained provider cleanup|Retired provider|Resources ·' tests/cloud_portal.cjs ;;
  apps) node --test tests/apps_shell.cjs tests/rail_shortcut_text_static.cjs ;;
  *) exit 2 ;;
esac
test -z "$(git status --porcelain)"
