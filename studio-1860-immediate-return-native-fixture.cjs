
/* The pre-ready key is deliberately distinct from a first-visible edit.
 * Do not forward, retry, or wait between Return and the actual first key. */
for(const role of ["owner","participant"])for(const key of ["Home","Tab"])
test(role+" immediate Return to app "+key+" keeps native keyboard ownership",async t=>{
  const {p,state,frame,log,start}=await interactive(t,role,1320);
  await start();
  const field=frame.locator("#build");
  await field.fill("748");
  await field.evaluate(el=>el.setSelectionRange(1,2,"backward"));
  const draft=p.locator(role==="owner"?"#draft":".ph-main textarea");
  await draft.fill("Keep this private.");
  await frame.locator("html[hidden][inert]").waitFor({state:"attached"});
  const documents=p.frames();
  assert.equal(documents.length,3);
  // Passive traces are installed before Return. They do not change focus,
  // read geometry, prevent an event or send a message.
  for(const doc of documents)await doc.evaluate(()=>{
    window.nativeReturnTrace=[];
    for(const type of ["keydown","focusin","focusout"])
      document.addEventListener(type,e=>{
        if(!e.isTrusted||type==="keydown"&&!["Home","Tab"].includes(e.key))return;
        const el=e.target,root=document.documentElement;
        nativeReturnTrace.push({type,key:e.key||null,target:el.id||el.textContent?.trim().slice(0,48)||el.tagName,
          hidden:root.hidden,inert:root.inert,focused:document.hasFocus()});
      },{capture:true,passive:true});
  });
  await button(p,"Return to app").press("Enter");
  await p.keyboard.press(key);
  // Only after the first key, observe the form's real visible boundary.
  await p.frameLocator(".ap-view-frame").locator("iframe").waitFor({state:"visible"});
  const actual=await Promise.all(documents.map(doc=>doc.evaluate(()=>{
    const el=document.activeElement,root=document.documentElement;
    return {focused:document.hasFocus(),active:el.id||el.textContent?.trim().slice(0,48)||el.tagName,
      tag:el.tagName,hidden:root.hidden,inert:root.inert,
      range:el.id==="build"?[el.selectionStart,el.selectionEnd,el.selectionDirection]:null,
      trace:nativeReturnTrace};
  })));
  console.log("NATIVE_IMMEDIATE_RETURN",JSON.stringify({role,key,documents:actual}));
  assert.equal(await draft.inputValue(),"Keep this private.");
  assert.equal(state.frames,1);assert.equal(log("view").length,1);
  assert.deepEqual(log("call"),[]);assert.deepEqual(log("receipt"),[]);
  if(key==="Tab"){
    const provider=actual[2],host=actual[0],exit=button(p,"Leave interactive view");
    assert.ok(provider.focused&&provider.active==="ask"||host.focused&&host.active==="Leave interactive view",
      "The actual first Tab must reach the next provider control or the native Studio exit");
    if(host.active==="Leave interactive view"){
      const box=await recheckGeometry(exit);assert.ok(box.focus&&box.focusVisible&&box.full&&box.hit,JSON.stringify(box));
    }
    assert.equal(await field.inputValue(),"748");
  }else{
    const provider=actual[2],observed=provider.trace.some(e=>e.type==="keydown"&&e.key==="Home"&&e.target==="build"&&!e.hidden&&!e.inert);
    // This is the original immediate-key oracle, not a first-visible
    // fallback. A key that never reached the editable field is adverse.
    assert.ok(provider.focused&&provider.active==="build"&&observed,"First Home did not reach the editable provider control");
    assert.deepEqual(provider.range?.slice(0,2),[0,0]);
    await p.keyboard.type("9");assert.equal(await field.inputValue(),"9748");
  }
});
