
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
  await log.evaluate(el=>{el.nativeReaderInputs=[];
    el.addEventListener("keydown",e=>{if(e.isTrusted)el.nativeReaderInputs.push(e.key);},{passive:true});
    el.addEventListener("scrollend",()=>{el.nativeReaderScrollEnd=el.scrollTop;},{passive:true});
  });
  const settleTravel=()=>p.waitForFunction(()=>{const el=document.querySelector("#messages");return !("onscrollend" in el)||el.nativeReaderScrollEnd===el.scrollTop;});
  await p.keyboard.press("End");await p.waitForFunction(()=>{const el=document.querySelector("#messages");return el.scrollHeight-el.clientHeight-el.scrollTop<1;});await paint();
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
  await p.setViewportSize({width,height:560});await paint();
  const small=await sample();
  await p.setViewportSize({width,height:760});await paint();
  const restored=await sample();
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
