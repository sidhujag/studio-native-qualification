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
case "$MODE" in
  focused)
    node --test --test-name-pattern='Member retirement ·|Fresh Resources offers shared hosts|Retained rental flags|Retained provider cleanup|Departments · custom display labels|Resources shows only the current SSH CPU check|Team Work ·|Workspace hierarchy ·|Workspace history ·|Shared goal · current saved goal|Work controls · same Back' tests/cloud_portal.cjs
    ;;
  participant)
    node --test tests/participants.cjs tests/participant_directory_reader_static.cjs tests/rail_shortcut_text_static.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
