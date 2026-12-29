#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c9841c51a66385fe8d04846bc0ca9b75a40d64b1
test "$(git rev-parse 'HEAD^{tree}')" = 38bc5e562cb79fab1fbc9d7dfec5fe1b8dfbaeb3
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
printf '%s\n' 'Five Chromium-only CDP/engine-specific event-order modes omitted; all other Shared Media pager variants exercised'
node --test --test-name-pattern='^(?!(?:Shared Media pager · native resize ownership (?:outward boundary wheel reordered|expired reordered outward wheel|stationary outward then raw scroll|stationary outward then raw return|programmatic then outward boundary))$)Shared Media pager' tests/cloud_portal.cjs
 test -z "$(git status --porcelain)"
