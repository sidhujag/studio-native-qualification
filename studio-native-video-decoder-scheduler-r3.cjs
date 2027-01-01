// Pure native decoder/scheduler control. No Studio JavaScript, network,
// account, data service, or application actions. Actual stock fixture bytes.
const {before,after,test}=require("node:test");
const assert=require("node:assert/strict"),fs=require("node:fs");
const {chromium,webkit}=require("playwright-core");
const engine=process.env.ENGINE,mode=process.env.MODE;
assert.ok(["chromium","webkit"].includes(engine));
assert.ok(["short-loop","short-once","long-loop"].includes(mode));
const bytes=fs.readFileSync(mode==="long-loop"?process.env.LONG_VIDEO:process.env.STOCK_VIDEO);
assert.ok(bytes.length>0&&bytes.length<256*1024);
let browser;
before(async()=>{
 browser=await(engine==="webkit"?webkit:chromium).launch();
 console.log("NATIVE_DECODER_ENGINE",JSON.stringify({engine,mode,version:browser.version(),bytes:bytes.length}));
});
after(()=>browser?.close());
const state=e=>({connected:e.isConnected,active:document.activeElement===e,hidden:document.hidden,visibility:document.visibilityState,focus:document.hasFocus(),fullscreen:!!document.fullscreenElement,webkitFullscreen:!!e.webkitDisplayingFullscreen,ready:e.readyState,network:e.networkState,paused:e.paused,ended:e.ended,current:e.currentTime,duration:e.duration,error:e.error?.code,clock:performance.now()});
for(const width of [320,1180])test("Native video decoder and real scheduler "+mode+" "+width,async t=>{
 const p=await browser.newPage({viewport:{width,height:760},isMobile:width<500,hasTouch:width<500,offline:true,serviceWorkers:"block"});
 t.after(()=>p.close());p.setDefaultTimeout(4000);
 const requests=[],origin="https://studio.example.invalid",html='<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,"><style>body{font:16px sans-serif}video{display:block;max-width:100%;width:280px}article{margin:16px;display:block}</style><main>'+[0,1,2].map(i=>'<article data-index="'+i+'"><button>Play recording '+i+'</button></article>').join("")+"</main>";
 await p.route("**/*",r=>{const url=r.request().url();requests.push(url);if(url===origin+"/")return r.fulfill({contentType:"text/html",body:html});return r.abort();});
 p.on("console",msg=>{if(msg.text().startsWith("NATIVE_PLAIN_VIDEO "))console.log(msg.text());});
 await p.goto(origin+"/");
 console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"origin",width,state:await p.evaluate(()=>({origin:location.origin,secure:isSecureContext,base:document.baseURI,canPlay:document.createElement("video").canPlayType("video/webm")}))}));
 assert.equal(await p.evaluate(()=>location.origin),origin);
 await p.evaluate(base64=>{
   const data=Uint8Array.from(atob(base64),c=>c.charCodeAt(0));
   window.nativeURLs=[];window.initialCalls=[];window.retried=false;
   for(const button of document.querySelectorAll("article button")){
     const row=button.parentElement,index=Number(row.dataset.index);
     button.onclick=()=>{
       if(index===1&&!retried){retried=true;button.textContent="Try again";return;}
       const blob=new Blob([data],{type:"video/webm"});const url=URL.createObjectURL(blob);nativeURLs.push(url);
       console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"blob",index,type:blob.type,size:blob.size,origin:location.origin,scheme:url.split("/").slice(0,3).join("/")}));
       const player=document.createElement("video");player.controls=true;player.playsInline=true;player.src=url;
       button.replaceWith(player);player.focus({preventScroll:true});
       player.addEventListener("error",()=>console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"native-error",index,code:player.error?.code,message:player.error?.message,network:player.networkState,ready:player.readyState})));
       initialCalls.push(index);player.play().catch(error=>console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"initial-rejected",index,error:error.name,message:error.message})));
     };
   }
 },bytes.toString("base64"));
 const rows=p.locator("article");
 for(let i=0;i<3;i++){
   const row=rows.nth(i),button=row.locator("button");
   await button.focus();await p.keyboard.press("Enter");
   if(i===1){await row.getByRole("button",{name:"Try again",exact:true}).waitFor();await p.keyboard.press("Enter");}
   const player=row.locator("video");await player.waitFor();
   await p.waitForFunction(i=>document.querySelectorAll("article")[i]?.querySelector("video")?.readyState>=2,i);
   await player.evaluate(e=>e.pause());
   const facts=await player.evaluate(state);assert.ok(facts.connected&&facts.active&&facts.ready>=2&&!facts.error,JSON.stringify(facts));
   console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"mounted",width,index:i,facts}));
 }
 assert.deepEqual(await p.evaluate(()=>initialCalls),[0,1,2]);
 const retained=await rows.nth(1).locator("video").elementHandle();await rows.nth(1).locator("video").focus();
 const before=await retained.evaluate(state);
 console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"before-resume",width,before}));
 await retained.evaluate(async(e,mode)=>{
   window.nativeVideoEvents=[];window.nativeVideoSamples=[];window.nativeVideoTimers=[];
   e.loop=mode!=="short-once";e.muted=true;
   for(const type of ["play","playing","waiting","stalled","ended","pause","error","emptied","abort","seeking","seeked"])e.addEventListener(type,()=>nativeVideoEvents.push({type,current:e.currentTime,time:performance.now()}));
   e.addEventListener("timeupdate",()=>{if(nativeVideoSamples.length<100)nativeVideoSamples.push({current:e.currentTime,time:performance.now()});});
   await e.play();
   const tick=ms=>{const value={ms,current:e.currentTime,paused:e.paused,ended:e.ended,hidden:document.hidden,focus:document.hasFocus(),time:performance.now()};nativeVideoTimers.push(value);console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"timer",...value}));};
   setTimeout(()=>tick(1000),1000);setTimeout(()=>tick(8000),8000);
 },mode);
 const started=await retained.evaluate(state);
 console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"started",width,before,started}));
 assert.ok(started.connected&&started.active&&!started.hidden&&started.focus&&!started.paused&&started.ready>=2);
 try{await p.waitForFunction(()=>nativeVideoTimers.some(x=>x.ms===8000),undefined,{timeout:24000});}
 catch(error){
   let timer;const deadline=new Promise(resolve=>{timer=setTimeout(()=>resolve({unresponsive:true}),1500);});
   try{console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"stall",width,status:await Promise.race([retained.evaluate(state).catch(e=>({error:e.name})),deadline])}));}
   finally{clearTimeout(timer);}
   throw error;
 }
 const final=await retained.evaluate(state),observed=await p.evaluate(()=>({events:nativeVideoEvents,samples:nativeVideoSamples,timers:nativeVideoTimers}));
 console.log("NATIVE_PLAIN_VIDEO "+JSON.stringify({event:"complete",width,mode,final,observed}));
 assert.ok(final.connected&&final.active&&!final.hidden&&final.focus&&final.ready>=2&&!final.error,JSON.stringify(final));
 assert.deepEqual(observed.timers.map(x=>x.ms),[1000,8000]);
 assert.ok(observed.samples.some(x=>x.current>0),JSON.stringify(observed));
 if(mode==="short-once"){
   assert.ok(final.ended&&final.paused&&observed.events.some(e=>e.type==="ended"),JSON.stringify({final,observed}));
 }else{
   assert.ok(!final.paused&&!final.ended&&!observed.events.some(e=>e.type==="error"||e.type==="emptied"||e.type==="abort"),JSON.stringify({final,observed}));
   if(mode==="long-loop")assert.ok(final.duration>=40&&final.current>started.current+1,JSON.stringify({final,started}));
 }
 await retained.evaluate(e=>e.pause());
 await p.evaluate(()=>{for(const url of nativeURLs)URL.revokeObjectURL(url);});
 assert.deepEqual(requests,[origin+"/"]);
});
