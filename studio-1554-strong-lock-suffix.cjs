
for(const width of [320,1180])for(const mode of ["healthy","offline"])
test("Standing permission · visibility check preserves existing workspace lock "+mode+" at "+width,async t=>{
 const {p,handlers,reads,posts}=await learningPage(t,width,"settings");
 const editor=p.locator("#service-permission input[name=evidence]"),summary=p.locator("#service-permission > summary");
 const review=p.locator("#service-permission").getByRole("button",{name:"Review permission",exact:true});
 await summary.press("Enter");await selectGrantMember(p,"eng");await p.selectOption(grantForm+"[name=target]","0");
 await p.fill(grantForm+"[name=limit]","2.00");await p.fill(grantForm+"[name=max]","0.50");
 await p.fill(grantForm+"[name=remedy]","Revoke read access");await editor.fill("Keep this newer draft");
 await editor.evaluate(input=>input.setSelectionRange(2,12,"backward"));
 assert.ok(await editor.isEditable()&&await review.isEnabled());
 const original=await editor.elementHandle(),snapshot=handlers.snapshot;
 const before=reads.filter(op=>op==="snapshot").length;
 if(mode==="offline"){
  handlers.snapshot=()=>({status:503,error:"Synthetic workspace offline."});
  await p.clock.fastForward(5200);
  await p.locator('#alert[data-offline="true"]').waitFor({state:"attached"});
  assert.ok(await editor.isDisabled()&&await review.isDisabled());
  assert.ok(await original.evaluate(el=>el.isConnected));assert.equal(await editor.inputValue(),"Keep this newer draft");
  assert.ok(reads.filter(op=>op==="snapshot").length>before);
 }
 const held=Promise.withResolvers(),started=Promise.withResolvers();
 t.after(()=>held.resolve());
 handlers.snapshot=async(...args)=>{started.resolve();await held.promise;return snapshot(...args);};
 await p.evaluate(()=>{for(const value of [true,false]){
  Object.defineProperty(document,"hidden",{value,configurable:true});
  document.dispatchEvent(new Event("visibilitychange"));
 }});
 await started.promise;
 const witness=()=>editor.evaluate(el=>({disabled:el.matches(":disabled"),focus:el===document.activeElement,value:el.value,
  selection:[el.selectionStart,el.selectionEnd,el.selectionDirection]}));
 const actual=await witness();
 console.log("GRANT_VISIBILITY_EXISTING_LOCK",JSON.stringify({width,mode,actual,reviewDisabled:await review.isDisabled()}));
 assert.ok(await review.isDisabled());assert.deepEqual(posts,[]);assert.ok(await original.evaluate(el=>el.isConnected));
 assert.equal(actual.value,"Keep this newer draft");
 if(mode==="offline"){
  assert.equal(actual.disabled,true,"A visibility check must not downgrade an existing workspace lock.");
 }else{
  assert.equal(actual.disabled,false);assert.equal(actual.focus,true);assert.deepEqual(actual.selection,[2,12,"backward"]);
  await p.keyboard.press("End");await p.keyboard.press(".");
  assert.equal(await editor.inputValue(),"Keep this newer draft.");assert.ok(await review.isDisabled());
  assert.deepEqual(posts,[]);
 }
 held.resolve();
 await p.waitForFunction(()=>document.querySelector("#service-permission form button.primary")?.matches(":enabled"));
 assert.ok(await editor.isEditable()&&await review.isEnabled());
 assert.equal(await editor.inputValue(),"Keep this newer draft"+(mode==="healthy"?".":""));
 assert.ok(await original.evaluate(el=>el.isConnected));assert.deepEqual(posts,[]);
});
