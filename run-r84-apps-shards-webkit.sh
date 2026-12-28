#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 3fd6b0c1bc74ee5305961de9c187c0cfb90a7564
test "$(git rev-parse 'HEAD^{tree}')" = 444d40f7ec0f8bd3be2dc81906870a850123978a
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
# No product or test changes: a complement makes the shell partitions exhaustive.
if [[ "$MODE" == shell* ]]; then
  pattern="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["shell"]["patterns"][int(sys.argv[2].removeprefix("shell"))])' "$WORK/manifest.json" "$MODE")"
  node --test --test-name-pattern="$pattern" tests/apps_shell.cjs | tee "$WORK/shard.log"
elif [[ "$MODE" == panel ]]; then
  node --test tests/apps_panel.cjs | tee "$WORK/shard.log"
elif [[ "$MODE" == rail ]]; then
  node --test tests/rail_shortcut_text_static.cjs | tee "$WORK/shard.log"
else exit 2; fi
python3 - <<'PY'
import json,pathlib,re,os,collections
w=pathlib.Path(os.environ["WORK"]);mode=os.environ["MODE"]
m=json.loads((w/"manifest.json").read_text());raw=(w/"shard.log").read_text()
patterns=m["shell"]["patterns"];shell=m["shell"]["names"]
assert len(shell)==len(set(shell))
assert all(sum(bool(re.search(p,n)) for p in patterns)==1 for n in shell)
expected=[n for n in shell if re.search(patterns[int(mode[-1])],n)] if mode.startswith("shell") else m[mode]
actual=re.findall(r"^✔ (.+) \([\d.]+ms\)$",raw,re.M)
assert collections.Counter(actual)==collections.Counter(expected),dict(mode=mode,expected=len(expected),actual=len(actual),missing=sorted(set(expected)-set(actual)),unexpected=sorted(set(actual)-set(expected)))
for key,want in (("tests",len(expected)),("pass",len(expected)),("fail",0),("skipped",0),("cancelled",0),("todo",0)):
    assert re.findall(r"^ℹ "+key+r" (\d+)\s*$",raw,re.M)==[str(want)],(mode,key)
print("SHARD_EXACT",json.dumps(dict(mode=mode,count=len(actual),names=sorted(actual))),flush=True)
PY
test -z "$(git status --porcelain)"
