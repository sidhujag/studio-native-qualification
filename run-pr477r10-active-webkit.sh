#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c472228c79a96fd8d560f2dcfa1f8d92ed8908e9
test "$(git rev-parse 'HEAD^{tree}')" = 27a5a909d083b49bfdff5b182d3e3fe98d978d8f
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
 media) printf '%s\n' '18 explicitly excluded Chromium-only CDP or unsupported WebKit mobile native-wheel cases; original R7 logs retained'; node --test --test-name-pattern='^(?!(?:Knowledge filter keyboard · deliberate horizontal wheel stays put until new focus at 320 text=2|Shared Media pager · wheel at 320 text=1|Shared Media pager · wheel at 320 text=2|Shared Media pager · wheel away and return vanished cursor at 320|Shared Media pager · wheel away and return prepended metadata at 320|Shared Media pager · wheel away and return prepend without anchoring at 320|Shared Media pager · native resize ownership wheel then resize|Shared Media pager · native resize ownership resize then wheel|Shared Media pager · native resize ownership outward boundary wheel|Shared Media pager · native resize ownership outward boundary wheel blocking|Shared Media pager · native resize ownership outward boundary wheel reordered|Shared Media pager · native resize ownership expired reordered outward wheel|Shared Media pager · native resize ownership stationary outward then raw scroll|Shared Media pager · native resize ownership stationary outward then raw return|Shared Media pager · native resize ownership inward boundary wheel|Shared Media pager · native resize ownership canceled outward then raw scroll|Shared Media pager · native resize ownership programmatic then outward boundary|Shared Media pager · native resize ownership wheel from interior then resize)$)(?:Agent2 main Shared Media passive|Shared Media ·|Shared Media pager|Knowledge filter (touch|keyboard))' tests/cloud_portal.cjs ;;
 photo) node --test --test-name-pattern='^Chats · approving members from Apps keeps a photo without a caption ready to send with a full row at double size$' tests/cloud_portal.cjs ;;
 research) node --test --test-name-pattern='Research editor · complete enlarged text and reachable Cancel|Research ·.*(keyboard reader|reading|scroll)|Calculation ·.*(fixed footer|ordinary)' tests/cloud_portal.cjs ;;
 static) node --test tests/learning_facts_bidi_static.cjs tests/loading_cue_static.cjs tests/rail_shortcut_text_static.cjs ;;
 *) exit 2 ;;
esac
test -z "$(git status --porcelain)"
