#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = bfd820fbe061830d4bd4c70c3e421f96c4ad387b
test "$(git rev-parse 'HEAD^{tree}')" = 572d8b8746663f467525ffee8aa9d39b76814745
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
  focused)
    node --test --test-name-pattern='Live call keyboard · withdrawal of a focused call|Chats profile · resizing an open emoji tray|Chats profile · enlarged photo error clears safely|Chats profile · a failed photo at triple text' tests/cloud_portal.cjs
    ;;
  participant)
    node --test --test-name-pattern='Pass53 passive participant page · native current indicator|Tasks, people, thread and return|Participant composer · new post during audience|A mention follows the current caret|Long insertions and text drops|Pass40 passive participant directory wheel|Rail shortcuts' tests/participants.cjs tests/rail_shortcut_text_static.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
