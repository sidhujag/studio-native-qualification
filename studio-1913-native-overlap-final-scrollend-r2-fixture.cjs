
/* Actual new native input while a previous keyboard scroll may be in flight.
 * The event order is recorded, not manufactured. No synthetic scroll event. */
for(const width of [320,1180])for(const mode of ["key","wheel","wheel then End"])
test("Native overlapping focused log input · "+width+" "+mode,async t=>{
  const {p,start,handlers,aster,posts}=await chatDesk(t,width,{wheel:mode.includes("wheel")});
  handlers.snapshot().members[0].independent=true;
  handlers.messages=member=>({member,items:Array.from({length:40},(_,i)=>({
    id:i+1,member_id:member,created_at:now-40+i,body:"Reader row "+(i+1)+" — Read the exact original note."
  }))});
  await start();await p.click(aster);
  const log=p.locator("#messages"),last=log.locator('[data-message="40"]');
  await last.waitFor();await p.fill("#draft","Unrelated draft");
  await log.evaluate(el=>{if(!el.hasAttribute("tabindex"))el.tabIndex=-1;el.focus({preventScroll:true});});
  const paint=()=>p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(done)))));
  const sample=()=>log.evaluate(async el=>{
    const {readablePosts}=await import("/ui.js");
    const box=el.getBoundingClientRect(),r=el.querySelector('[data-message="40"]').getBoundingClientRect();
    const first=[...readablePosts(el,box)][0];
    return {width:el.clientWidth,height:el.clientHeight,top:el.scrollTop,limit:el.scrollHeight-el.clientHeight,
      anchor:first?{id:first.id,y:first.rect.top-box.top}:null,lastBottom:r.bottom,bottom:box.bottom,
      focus:document.activeElement===el&&document.hasFocus(),draft:document.querySelector("#draft").value};
  });
  await p.keyboard.press("End");await p.waitForFunction(()=>{const el=document.querySelector("#messages");return el.scrollHeight-el.clientHeight-el.scrollTop<1;});await paint();
  // Move away, establish a real settled reader, then begin a second PageUp.
  await log.evaluate(el=>el.addEventListener("scrollend",()=>{el.nativeOverlapEnd=el.scrollTop;},{passive:true}));
  await p.keyboard.press("PageUp");await p.waitForFunction(()=>{const el=document.querySelector("#messages");return el.scrollHeight-el.clientHeight-el.scrollTop>100&&(!("onscrollend" in el)||el.nativeOverlapEnd===el.scrollTop);});await paint();
  const before=await sample();assert.ok(before.focus&&before.anchor&&before.top>500&&before.limit-before.top>100);
  if(mode.includes("wheel")){
    const r=await log.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);
  }
  await log.evaluate(el=>{
    el.nativeOverlap=[];
    for(const type of ["keydown","wheel","scroll","scrollend"])
      el.addEventListener(type,e=>{if(e.isTrusted)el.nativeOverlap.push({type,key:e.key||null,delta:e.deltaY||0,top:el.scrollTop});},{passive:true});
    window.addEventListener("resize",()=>el.nativeOverlap.push({type:"resize",top:el.scrollTop}),{passive:true});
  });
  // Do not wait for the second PageUp to settle before the next trusted input.
  await p.keyboard.press("PageUp");
  if(mode==="key")await p.keyboard.press("ArrowUp");
  else await p.mouse.wheel(0,-240);
  await p.setViewportSize({width,height:560});
  if(mode==="wheel then End")await p.keyboard.press("End");
  // A first scrollend can precede queued movement from the other native
  // gesture. Observe each actual subsequent movement, and require a new
  // trusted final scrollend at the exact sampled coordinate before resize.
  const finalNative=()=>log.evaluate(el=>{
    const events=el.nativeOverlap;
    const resize=events.findIndex(e=>e.type==="resize");
    const lastInput=events.findLastIndex(e=>e.type==="keydown"||e.type==="wheel");
    const end=events.findLastIndex(e=>e.type==="scrollend");
    if(end<=Math.max(resize,lastInput)||resize<0)return null;
    const terminal=events[end].top;
    if(el.scrollTop!==terminal||events.slice(end+1).some(e=>e.type==="scroll"&&e.top!==terminal))return null;
    return {end,terminal,count:events.length};
  });
  let chosen,observed,events;
  try{
    for(;;){
      await p.waitForFunction(({before,tail})=>{
        const el=document.querySelector("#messages"),events=el.nativeOverlap;
        const resize=events.findIndex(e=>e.type==="resize"),end=events.findLastIndex(e=>e.type==="scrollend");
        const lastInput=events.findLastIndex(e=>e.type==="keydown"||e.type==="wheel");
        if(resize<0||end<=Math.max(resize,lastInput))return false;
        const terminal=events[end].top;
        return (tail?el.scrollHeight-el.clientHeight-el.scrollTop<1:el.scrollTop<before-80)&&
          terminal===el.scrollTop&&!events.slice(end+1).some(e=>e.type==="scroll"&&e.top!==terminal);
      },{before:before.top,tail:mode==="wheel then End"});
      const terminal=await finalNative();
      if(!terminal)continue;
      // Observe the same real terminal event through paint and sampling.
      // If any ongoing native movement arrives, wait for its own scrollend.
      await paint();
      chosen=await sample();observed=await finalNative();
      if(observed&&observed.end===terminal.end&&chosen.top===observed.terminal)break;
    }
    events=await log.evaluate(el=>el.nativeOverlap.slice());
    console.log("NATIVE_OVERLAP_TERMINAL",JSON.stringify({width,mode,before,chosen,observed,events}));
  }catch(error){
    console.log("NATIVE_OVERLAP_UNSETTLED",JSON.stringify({width,mode,before,actual:await sample(),events:await log.evaluate(el=>el.nativeOverlap)}));
    throw error;
  }
  await p.setViewportSize({width,height:760});await paint();
  const restored=await sample(),afterEvents=await log.evaluate((el,count)=>el.nativeOverlap.slice(count),observed.count);
  console.log("NATIVE_OVERLAPPING_LOG",JSON.stringify({width,mode,before,chosen,restored,observed,events,afterEvents}));
  assert.ok(chosen.focus&&restored.focus&&chosen.width===before.width&&chosen.height<before.height&&restored.height===before.height);
  assert.deepEqual([chosen.draft,restored.draft],["Unrelated draft","Unrelated draft"]);
  const input=events.filter(e=>e.type==="keydown"||e.type==="wheel");
  assert.deepEqual(input.map(e=>e.type==="wheel"?"wheel":e.key),mode==="key"?["PageUp","ArrowUp"]:mode==="wheel"?["PageUp","wheel"]:["PageUp","wheel","End"]);
  const first=events.findIndex(e=>e.type==="keydown"&&e.key==="PageUp"),second=events.findIndex((e,i)=>i>first&&(e.type==="keydown"||e.type==="wheel"));
  assert.ok(first>=0&&second>first);
  // Require native evidence of overlapping input, not merely sequential
  // completed gestures. A browser which completed the first gesture
  // before the second is a distinct setup outcome, not a passed overlap.
  assert.ok(!events.slice(first+1,second).some(e=>e.type==="scrollend"),"Native first gesture settled before the second input");
  const resized=events.findIndex((e,i)=>i>second&&e.type==="resize");
  assert.ok(resized>second&&events.slice(resized+1).some(e=>e.type==="scrollend"),
    "Native overlap and resize must actually precede the final observed scrollend");
  if(mode==="wheel then End"){
    for(const s of [chosen,restored])assert.ok(s.limit-s.top<1&&s.lastBottom<=s.bottom+1,JSON.stringify(s));
  }else{
    assert.ok(chosen.anchor&&restored.anchor&&Number(chosen.anchor.id)<Number(before.anchor.id)&&chosen.limit-chosen.top>40);
    assert.equal(restored.anchor.id,chosen.anchor.id);
    assert.ok(Math.abs(restored.anchor.y-chosen.anchor.y)<=1,JSON.stringify({chosen,restored}));
  }
  assert.deepEqual(posts,[]);
});
