#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 68a07e279279230087f09126864a329aa7b51566
test "$(git rev-parse 'HEAD^{tree}')" = 1517f6b459d57280b0b3db73023a932ce35a389c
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
 footer) node --test --test-name-pattern='App settings · a late form footer|App settings · a short panel keeps form actions|App settings · reopening after close and withdrawal|App settings · failed access refresh releases the form|Guest mast · brand, sign out and directory survive enlarged type and recovery|App settings · long form' tests/apps_shell.cjs ;;
 profile) node --test --test-name-pattern='Profile actions ·|Profile reading ·|Profile archive · a repeat tap|Work return ·|Team Work · (full history|delayed Back|Back keeps)|Team masthead ·|Task sidebar · Back to Tasks|Pass27 task linkage coarse touch' tests/cloud_portal.cjs ;;
 reader) node --test --test-name-pattern='Team Work · (resize before Next|landscape|Ready jump destination|ready task shortcut|signed long owner|long signed owner)|Team reader · stacking lanes|Team Work · a long department|Thread continuity ·|Wrapped mention ·' tests/cloud_portal.cjs ;;
 photo) node --test --test-name-pattern='Chats profile ·|Owner composer · Preview|Team tasks · (growing a photo|Preview access)|Chats · approving members from Apps|Chats · a changed audience' tests/cloud_portal.cjs ;;
 participants) node --test tests/participants.cjs ;;
 voice) node --test --test-name-pattern='Live call keyboard ·|Independent voice ·|Private call (status|interruption)|Private calls can cross|Owner composer · implicit mention follows native caret' tests/cloud_portal.cjs ;;
 resources) node --test --test-name-pattern='Member retirement ·|Shared resources|Retained provider cleanup|Retired provider|Resources ·' tests/cloud_portal.cjs ;;
 apps) node --test tests/apps_shell.cjs tests/apps_panel.cjs tests/rail_shortcut_text_static.cjs ;;
 team) node --test --test-name-pattern='Team masthead ·|Team Work ·|Team Work board|Team tasks ·|Team contact convergence ·|Team filters ·|Team assignment states ·|Team roster recovery ·|Team interrupted recovery ·|Owner decision reading · (focused control stays visible after a longer|Later stays visible after|keyboard recovery during submission with|denied retry (respects a deliberate wheel|keeps Later in view|when loading fits)|pending focus follows|Space press across|pointer press across|unconfirmed answer describes|recovered load keeps|a refused retry preserves|unresolved answers after a refused edit|two outstanding answers|rate limit after withdrawal)' tests/cloud_portal.cjs ;;
 chat) node --test --test-name-pattern='Channel history ·|Archived thread ·|Linked archive ·|Profile archive ·' tests/cloud_portal.cjs ;;
 media) node --test --test-name-pattern='Agent2 main Shared Media passive|Shared Media ·|Shared Media pager|Knowledge filter (touch|keyboard)' tests/cloud_portal.cjs ;;
 *) exit 2 ;;
esac
test -z "$(git status --porcelain)"
