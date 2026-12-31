
// Exact current app identity must not be rebound to a different visible
// shortcut while the same trusted keyboard press is pending. Intercept
// every final click locally: no provider call or App action can be sent.
for(const width of [320,1180])for(const mode of ["unchanged","renamed","provider changed","removed"])
test("Pinned Apps · held own shortcut identity retirement "+width+" "+mode,async t=>{
 const {p,app,channel,state,requests,writes}=await mount(t,{width,height:640});
 app.pinned=true;const second={...app,id:"second",name:"Another app"};let items=[second,app];
 state.hook=d=>d.action==="catalog"?{items,pins:items,next:null}:null;
 await button(p,"Find & apps").click();await p.locator(".ap-row").first().waitFor();await button(p,"Close Apps").click();
 const nav=p.locator("#nav .apps-nav"),pin=nav.locator('.apps-pin[data-app="lab"]');
 await button(p,"Find & apps").focus();await nextAction(p);await nextAction(p);
 assert.ok(await pin.evaluate(e=>e===document.activeElement&&e.matches(":focus-visible")));
 const handle=await pin.elementHandle();
 await p.evaluate(()=>{window.heldOwnShortcutClicks=[];document.addEventListener("click",e=>{const pin=e.target.closest("#nav .apps-pin");if(pin&&e.isTrusted){heldOwnShortcutClicks.push({id:pin.dataset.app,name:pin.textContent,title:pin.title});e.preventDefault();e.stopImmediatePropagation();}},true);});
 await p.keyboard.down("Space");
 const before=await pin.evaluate(e=>({active:e.matches(":active"),focus:e===document.activeElement,name:e.textContent,title:e.title}));
 assert.ok(before.active&&before.focus,JSON.stringify(before));
 const next=mode==="renamed"?{...app,name:"Different fictional App",revision:"r2"}:mode==="provider changed"?{...app,provider:"Different fictional service",revision:"r2"}:app;
 items=mode==="removed"?[{...second,name:"Updated sibling"}]:[{...second,name:"Updated sibling"},next];
 const response=p.waitForResponse(r=>r.url().includes("op=snapshot"));channel.app_revision++;
 await p.clock.fastForward(6500);await (await response).finished();
 await p.waitForFunction(names=>{const rows=document.querySelectorAll("#nav .apps-pin");return rows.length===names.length&&[...rows].every((r,i)=>r.dataset.app===names[i].id&&r.textContent===names[i].name&&r.title.includes(names[i].provider));},items.map(({id,name,provider})=>({id,name,provider})));
 const observed=await handle.evaluate(e=>({connected:e.isConnected,active:e.matches(":active"),focus:e===document.activeElement,name:e.textContent,title:e.title}));
 await p.keyboard.up("Space");await p.clock.runFor(34);
 const clicks=await p.evaluate(()=>heldOwnShortcutClicks);
 console.log("PIN_OWN_IDENTITY",JSON.stringify({width,mode,before,observed,clicks}));
 if(mode==="unchanged"){
   assert.ok(observed.connected&&observed.focus&&observed.active,JSON.stringify(observed));
   assert.deepEqual(clicks,[{id:"lab",name:before.name,title:before.title}]);
 }else{
   if(mode==="removed")assert.equal(observed.connected,false);
   assert.deepEqual(clicks,[],"A retired visible shortcut must not consume the original held press");
 }
 assert.ok(!requests.some(r=>["call","share","vote","respond"].includes(r.action)));assert.deepEqual(writes,[]);
});
