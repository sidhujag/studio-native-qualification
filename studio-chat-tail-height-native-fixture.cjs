
/* Native focused log height-only diagnostic. No generated scroll events. */
for(const width of [320,1180])for(const mode of ["tail","away","return","growth above","growth below"])
test("Native focused log height continuity · "+width+" "+mode,async t=>{
  const {p,start,handlers,aster,posts}=await chatDesk(t,width,{height:760});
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
    const bounds=el.getBoundingClientRect(),r=el.querySelector('[data-message="40"]').getBoundingClientRect();
    const first=[...readablePosts(el,bounds)][0];
    return {width:el.clientWidth,height:el.clientHeight,top:el.scrollTop,limit:el.scrollHeight-el.clientHeight,
      focused:document.activeElement===el,hasFocus:document.hasFocus(),lastBottom:r.bottom,bottom:bounds.bottom,
      anchor:first?{id:first.id,y:first.rect.top-bounds.top}:null,draft:document.querySelector("#draft").value};
  });
  await log.evaluate(el=>{
    el.nativeReaderInputs=[];el.nativeGeometry=[];
    const record=type=>el.nativeGeometry.push({type,viewport:innerHeight,displayWidth:el.clientWidth,
      height:el.clientHeight,top:el.scrollTop,limit:el.scrollHeight-el.clientHeight});
    el.addEventListener("keydown",e=>{if(e.isTrusted){el.nativeReaderInputs.push(e.key);record("input");}},{passive:true});
    el.addEventListener("scroll",e=>{if(e.isTrusted)record("scroll");},{passive:true});
    el.addEventListener("scrollend",e=>{if(e.isTrusted){el.nativeReaderScrollEnd=el.scrollTop;record("scrollend");}},{passive:true});
    window.addEventListener("resize",()=>record("resize"),{passive:true});
    const observer=new ResizeObserver(()=>record("layout"));observer.observe(el);
  });
  const checkpoint=()=>log.evaluate(el=>({count:el.nativeGeometry.length,top:el.scrollTop,height:el.clientHeight,width:el.clientWidth}));
  const settleTravel=()=>p.waitForFunction(()=>{const el=document.querySelector("#messages");return !("onscrollend" in el)||el.nativeReaderScrollEnd===el.scrollTop;});
  // Observe actual native layout delivery. If a scroll moved the log,
  // require its own terminal scrollend, not merely a prior End sample.
  // No movement is also a measured result: do not wait for desired bottom.
  const resizeAndObserve=async(height,prior)=>{
    await p.setViewportSize({width,height});
    const terminal=()=>log.evaluate((el,{height,prior})=>{
      const events=el.nativeGeometry.slice(prior.count);
      const layout=events.findLastIndex(e=>e.type==="layout"&&e.viewport===height);
      const resize=events.findLastIndex(e=>e.type==="resize"&&e.viewport===height);
      if(layout<0||resize<0||innerHeight!==height||el.clientWidth!==prior.width||el.clientHeight===prior.height)return null;
      const top=el.scrollTop;
      let previous=prior.top,lastTravel=-1;
      for(let i=0;i<events.length;i++){
        const e=events[i];
        if(e.top!==previous){lastTravel=i;previous=e.top;}
      }
      const end=events.findLastIndex(e=>e.type==="scrollend"&&e.top===top);
      if(lastTravel>=0&&("onscrollend" in el)&&end<lastTravel)return null;
      if(previous!==top)return null;
      return {layout,resize,end,lastTravel,top,height:el.clientHeight,count:events.length};
    },{height,prior});
    let terminalState,observed,geometry;
    for(;;){
      await p.waitForFunction(({height,prior})=>{
        const el=document.querySelector("#messages"),events=el.nativeGeometry.slice(prior.count);
        const layout=events.findLastIndex(e=>e.type==="layout"&&e.viewport===height);
        const resize=events.findLastIndex(e=>e.type==="resize"&&e.viewport===height);
        if(layout<0||resize<0||innerHeight!==height||el.clientWidth!==prior.width||el.clientHeight===prior.height)return false;
        const top=el.scrollTop;let previous=prior.top,lastTravel=-1;
        for(let i=0;i<events.length;i++)if(events[i].top!==previous){lastTravel=i;previous=events[i].top;}
        const end=events.findLastIndex(e=>e.type==="scrollend"&&e.top===top);
        return previous===top&&(lastTravel<0||!("onscrollend" in el)||end>=lastTravel);
      },{height,prior});
      terminalState=await terminal();if(!terminalState)continue;
      await paint();geometry=await sample();observed=await terminal();
      if(observed&&observed.top===geometry.top&&observed.height===geometry.height&&observed.lastTravel===terminalState.lastTravel&&observed.layout===terminalState.layout)break;
    }
    return {geometry,observed,events:await log.evaluate((el,count)=>el.nativeGeometry.slice(count),prior.count)};
  };
  const initial=await checkpoint();
  await p.keyboard.press("End");await p.waitForFunction(()=>{const el=document.querySelector("#messages");return el.scrollHeight-el.clientHeight-el.scrollTop<1;});
  if((await checkpoint()).top!==initial.top)await settleTravel();
  await paint();
  const tail=await sample();
  assert.ok(tail.focused&&tail.hasFocus&&tail.limit>tail.height&&tail.limit-tail.top<1);
  if(mode!=="tail"){
    await p.keyboard.press("PageUp");
    await p.waitForFunction(top=>document.querySelector("#messages").scrollTop<top-80,tail.top);await settleTravel();await paint();
    const chosen=await sample();assert.ok(chosen.focused&&chosen.limit-chosen.top>80&&chosen.anchor);
    if(mode==="return"){
      await p.keyboard.press("End");
      await p.waitForFunction(()=>{const el=document.querySelector("#messages");return el.scrollHeight-el.clientHeight-el.scrollTop<1;});await settleTravel();await paint();
    }
  }
  const before=await sample(),following=mode==="tail"||mode==="return";
  assert.ok(before.focused&&before.hasFocus&&before.anchor);
  if(following)assert.ok(before.limit-before.top<1);
  else assert.ok(before.limit-before.top>80);
  // Native CSS layout change, not a synthetic scroll. Growth occurs outside
  // the chosen anchor. Measure actual anchor before the genuine viewport resize.
  if(mode.startsWith("growth")){
    const id=mode==="growth above"?1:40;
    assert.notEqual(String(before.anchor.id),String(id));
    await log.evaluate((el,id)=>{
      el.querySelector('[data-message="'+id+'"] .bubble').style.paddingBlockEnd="96px";
    },id);
    await paint();
  }
  const grown=await sample();
  assert.ok(grown.focused&&grown.hasFocus&&grown.width===before.width);
  if(mode.startsWith("growth"))assert.ok(grown.limit>before.limit+50);
  let shrink,restore;
  try{
    shrink=await resizeAndObserve(560,await checkpoint());
    restore=await resizeAndObserve(760,await checkpoint());
  }catch(error){
    console.log("NATIVE_FOCUSED_LOG_LAYOUT_UNSETTLED",JSON.stringify({width,mode,actual:await sample(),events:await log.evaluate(el=>el.nativeGeometry)}));
    throw error;
  }
  const small=shrink.geometry,restored=restore.geometry;
  console.log("NATIVE_FOCUSED_LOG_LAYOUT",JSON.stringify({width,mode,shrink,restore}));
  const inputs=await log.evaluate(el=>el.nativeReaderInputs);
  console.log("NATIVE_FOCUSED_LOG",JSON.stringify({width,mode,tail,before,grown,small,restored,inputs}));
  assert.ok(small.height<grown.height&&small.width===grown.width,"Native height-only log layout is required");
  assert.ok(restored.height===grown.height&&restored.width===grown.width);
  assert.deepEqual(inputs,mode==="tail"?["End"]:mode==="return"?["End","PageUp","End"]:["End","PageUp"]);
  for(const state of [grown,small,restored]){
    assert.ok(state.focused&&state.hasFocus);assert.equal(state.draft,"Unrelated draft");
    if(following)assert.ok(state.limit-state.top<1&&state.lastBottom<=state.bottom+1,JSON.stringify(state));
    else{
      assert.ok(state.limit-state.top>40,JSON.stringify(state));
      assert.equal(state.anchor.id,before.anchor.id);
      assert.ok(Math.abs(state.anchor.y-before.anchor.y)<=1,JSON.stringify({before,state}));
    }
  }
  assert.deepEqual(posts,[]);
});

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

/* Start at a genuinely pinned narrow-height tail. A new trusted input
 * during height restore must win over the previously saved bottom. */
for(const width of [320,1180])for(const mode of ["PageUp","wheel","near wheel"])
test("Native exact tail height restore with "+width+" "+mode,async t=>{
  const {p,start,handlers,aster,posts}=await chatDesk(t,width,{wheel:mode.includes("wheel")});
  handlers.snapshot().members[0].independent=true;
  handlers.messages=member=>({member,items:Array.from({length:40},(_,i)=>({
    id:i+1,member_id:member,created_at:now-40+i,body:"Reader row "+(i+1)+" — Read the exact original note."
  }))});
  await start();await p.click(aster);
  const log=p.locator("#messages");await log.locator('[data-message="40"]').waitFor();await p.fill("#draft","Unrelated draft");
  await log.evaluate(e=>{if(!e.hasAttribute("tabindex"))e.tabIndex=-1;e.focus({preventScroll:true});});
  const paint=()=>p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(done)))));
  const sample=()=>log.evaluate(async e=>{
    const {readablePosts}=await import("/ui.js"),bounds=e.getBoundingClientRect(),first=[...readablePosts(e,bounds)][0];
    return {width:e.clientWidth,height:e.clientHeight,top:e.scrollTop,limit:e.scrollHeight-e.clientHeight,
      anchor:first?{id:first.id,y:first.rect.top-bounds.top}:null,focus:document.activeElement===e&&document.hasFocus(),
      draft:document.querySelector("#draft").value};
  });
  await p.setViewportSize({width,height:560});await paint();
  // This is a fresh explicit user choice, before the measured restore.
  await p.keyboard.press("End");
  await p.waitForFunction(()=>{const e=document.querySelector("#messages");return e.scrollHeight-e.clientHeight-e.scrollTop<1;});
  await paint();const pinned=await sample();assert.ok(pinned.focus&&pinned.limit-pinned.top<1&&pinned.anchor);
  if(mode.includes("wheel")){const r=await log.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);}
  await log.evaluate(e=>{
    e.tailInputEvents=[];
    const record=(event)=>e.tailInputEvents.push({type:event.type,key:event.key||null,delta:event.deltaY||0,top:e.scrollTop,
      limit:e.scrollHeight-e.clientHeight,height:e.clientHeight,viewport:innerHeight});
    for(const type of ["keydown","wheel","scroll","scrollend"])e.addEventListener(type,event=>{if(event.isTrusted)record(event);},{passive:true});
    window.addEventListener("resize",record,{passive:true});
    const ro=new ResizeObserver(()=>record({type:"layout"}));ro.observe(e);
  });
  if(mode==="near wheel"){
    await p.mouse.wheel(0,-20);
    await p.waitForFunction(top=>{const e=document.querySelector("#messages"),tail=e.tailInputEvents.findLast(x=>x.type==="scrollend");
      return e.scrollTop<top&&tail?.top===e.scrollTop;},pinned.top);
    await paint();
  }else if(mode==="PageUp")await p.keyboard.press("PageUp");
  else await p.mouse.wheel(0,-240);
  const chosenBefore=await sample();
  await p.setViewportSize({width,height:760});
  const terminal=()=>log.evaluate(e=>{
    const events=e.tailInputEvents,resize=events.findLastIndex(x=>x.type==="resize"&&x.viewport===760),layout=events.findLastIndex(x=>x.type==="layout"&&x.viewport===760);
    const end=events.findLastIndex(x=>x.type==="scrollend");
    if(resize<0||layout<0||end<resize||events[end].top!==e.scrollTop||events.slice(end+1).some(x=>x.type==="scroll"&&x.top!==e.scrollTop))return null;
    return {resize,layout,end,top:e.scrollTop};
  });
  let actual,observed;
  try{
    for(;;){
      await p.waitForFunction(()=>{
        const e=document.querySelector("#messages"),a=e.tailInputEvents,resize=a.findLastIndex(x=>x.type==="resize"&&x.viewport===760),layout=a.findLastIndex(x=>x.type==="layout"&&x.viewport===760),end=a.findLastIndex(x=>x.type==="scrollend");
        return resize>=0&&layout>=0&&end>=resize&&a[end].top===e.scrollTop&&!a.slice(end+1).some(x=>x.type==="scroll"&&x.top!==e.scrollTop);
      });
      const first=await terminal();if(!first)continue;await paint();actual=await sample();observed=await terminal();
      if(observed&&observed.end===first.end&&observed.top===actual.top)break;
    }
  }catch(error){
    console.log("NATIVE_TAIL_INPUT_UNSETTLED",JSON.stringify({width,mode,pinned,chosenBefore,actual:await sample(),events:await log.evaluate(e=>e.tailInputEvents)}));
    throw error;
  }
  const events=await log.evaluate(e=>e.tailInputEvents);
  console.log("NATIVE_TAIL_INPUT",JSON.stringify({width,mode,pinned,chosenBefore,actual,observed,events}));
  assert.ok(actual.focus&&actual.width===pinned.width&&actual.height>pinned.height&&actual.anchor);
  assert.equal(actual.draft,"Unrelated draft");assert.deepEqual(posts,[]);
  const inputs=events.filter(x=>x.type==="keydown"||x.type==="wheel");
  assert.deepEqual(inputs.map(x=>x.type==="wheel"?"wheel":x.key),[mode==="PageUp"?"PageUp":"wheel"]);
  if(mode==="near wheel"){
    assert.ok(chosenBefore.limit-chosenBefore.top>0&&chosenBefore.limit-chosenBefore.top<40,"Actual near-tail selection required");
    assert.ok(actual.limit-actual.top>0,"A deliberate settled near-tail must not be forced to latest");
  }else{
    // Require actual movement after input and overlapping resize, not an
    // earlier completed gesture that happens to have a similar geometry.
    const input=events.findIndex(x=>x.type==="keydown"||x.type==="wheel");
    assert.ok(!events.slice(input+1,observed.resize).some(x=>x.type==="scrollend"),"Native gesture settled before resize");
    assert.ok(actual.limit-actual.top>50&&Number(actual.anchor.id)<Number(pinned.anchor.id),JSON.stringify(actual));
  }
});
