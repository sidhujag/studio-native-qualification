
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
