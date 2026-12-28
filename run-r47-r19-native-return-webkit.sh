#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = ba05e8e6bcfcb08f383951414b9d89713fce3dae
test "$(git rev-parse 'HEAD^{tree}')" = 9563c3d736dc5abace74b98d608708f4ba51a324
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
test "$(git hash-object tests/cloud_portal.cjs)" = bf2f5336b3d9e3cab62379e289cbfa026458ffb5
trap 'rm -f tests/cloud_portal_native_wheel_diagnostic.cjs' EXIT
node <<'JS'
const fs=require("node:fs"),crypto=require("node:crypto");
const patch={"old":"      await p.mouse.move(Math.min(width-30,200),100);await p.mouse.wheel(0,-120);\n      await p.waitForFunction(y=>scrollY<y-60,parked.y);\n      const away=await snapshot();await p.mouse.wheel(0,parked.y-away.y);\n      await p.waitForFunction(y=>Math.abs(scrollY-y)<=1,parked.y);","replace":"      if([320,1180].includes(width)&&[\"wheel return\",\"success return\",\"removed return\"].includes(mode)){\n        // CI diagnostic only: WebKit can report the first displaced sample\n        // before a native wheel has settled. Keep the original physical\n        // gesture and strict return geometry under one 4-second deadline.\n        await p.evaluate(()=>{\n          const events=new AbortController(),trace=[];\n          window.resourceWheelProbe={events,trace};\n          window.addEventListener(\"wheel\",e=>trace.push({kind:\"wheel\",trusted:e.isTrusted,\n            delta:e.deltaY,mode:e.deltaMode,x:e.clientX,y:e.clientY,offset:scrollY,\n            target:e.target?.id||e.target?.tagName,stamp:e.timeStamp}),\n            {capture:true,passive:true,signal:events.signal});\n          window.addEventListener(\"scroll\",()=>trace.push({kind:\"scroll\",offset:scrollY,stamp:performance.now()}),\n            {passive:true,signal:events.signal});\n        });\n        const samples=[],deadline=performance.now()+4000;\n        const remaining=()=>Math.max(1,Math.floor(deadline-performance.now()));\n        const settle=async from=>{\n          let last=NaN,stable=0,moved=false;\n          while(performance.now()<deadline){\n            const y=await p.evaluate(()=>scrollY);\n            samples.push({offset:y,elapsed:Math.round(4000-remaining())});\n            moved||=y!==from;\n            stable=moved&&y===last?stable+1:0;\n            last=y;\n            if(stable>=3)return y;\n            await new Promise(resolve=>setTimeout(resolve,40));\n          }\n          throw Error(\"Native wheel did not settle within the original deadline.\");\n        };\n        try{\n          await p.mouse.move(Math.min(width-30,200),100);\n          await p.mouse.wheel(0,-120);\n          await p.waitForFunction(y=>scrollY<y-60,parked.y,{timeout:remaining()});\n          let y=await settle(parked.y);\n          assert.ok(y<parked.y-60,\"The native reader must first travel more than 60px.\");\n          for(let i=0;i<3&&Math.abs(y-parked.y)>1;i++){\n            await p.mouse.wheel(0,parked.y-y);\n            y=await settle(y);\n          }\n          assert.ok(Math.abs(y-parked.y)<=1,JSON.stringify({parked,y,samples}));\n          const trace=await p.evaluate(()=>resourceWheelProbe.trace);\n          const wheel=trace.filter(e=>e.kind===\"wheel\");\n          assert.ok(wheel.length>=2&&wheel.every(e=>e.trusted)&&wheel[0].delta<0&&\n            wheel.slice(1).some(e=>e.delta>0),JSON.stringify(trace));\n          assert.ok(trace.some(e=>e.kind===\"scroll\"&&e.offset<parked.y-60),JSON.stringify(trace));\n        }finally{\n          const trace=await p.evaluate(()=>{const {events,trace}=resourceWheelProbe;events.abort();delete window.resourceWheelProbe;return trace;});\n          console.log(\"RESOURCE_NATIVE_WHEEL_RETURN\",JSON.stringify({width,id,mode,parked,samples,trace}));\n        }\n      }else{\n        await p.mouse.move(Math.min(width-30,200),100);await p.mouse.wheel(0,-120);\n        await p.waitForFunction(y=>scrollY<y-60,parked.y);\n        const away=await snapshot();await p.mouse.wheel(0,parked.y-away.y);\n        await p.waitForFunction(y=>Math.abs(scrollY-y)<=1,parked.y);\n      }"};
const s=fs.readFileSync("tests/cloud_portal.cjs","utf8");
if(s.split(patch.old).length!==2)throw Error("Exact source anchor mismatch");
const out=s.replace(patch.old,()=>patch.replace);
fs.writeFileSync("tests/cloud_portal_native_wheel_diagnostic.cjs",out,{flag:"wx"});
console.log("DIAGNOSTIC_COPY_SHA256",crypto.createHash("sha256").update(out).digest("hex"));
JS
node --test --test-name-pattern='Resources · passive selector reader context (320|1180) server (wheel return|success return|removed return)' tests/cloud_portal_native_wheel_diagnostic.cjs
rm -f tests/cloud_portal_native_wheel_diagnostic.cjs
trap - EXIT
test -z "$(git status --porcelain)"
