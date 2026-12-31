
// The same exact current native shortcut owns the press. The local
// capture observer runs after the target's normal destination guard and
// before the App onclick; no actual App or provider action is invoked.
for(const width of [320,1180])for(const driver of ["Space","pointer"])for(const mode of ["unchanged","renamed","provider changed","changed then returned","removed"])
test("Pinned Apps · own destination native press "+[width,driver,mode].join(" "),async t=>{
 const {p,app,channel,state,requests,writes}=await mount(t,{width,height:640});
 app.pinned=true;const second={...app,id:"second",name:"Another app"};let items=[second,app];
 state.hook=d=>d.action==="catalog"?{items,pins:items,next:null}:null;
 await button(p,"Find & apps").click();await p.locator(".ap-row").first().waitFor();await button(p,"Close Apps").click();
 const nav=p.locator("#nav .apps-nav"),pin=nav.locator('.apps-pin[data-app="lab"]');
 await button(p,"Find & apps").focus();await nextAction(p);await nextAction(p);
 assert.ok(await pin.evaluate(e=>e===document.activeElement&&e.matches(":focus-visible")));
 const handle=await pin.elementHandle();
 await pin.evaluate(el=>{
   window.ownPinTrace={clicks:[],downs:[],others:[]};
   document.addEventListener("click",e=>{const other=e.target.closest("#nav .apps-pin");if(e.isTrusted&&other&&other!==el){ownPinTrace.others.push(other.dataset.app);e.preventDefault();e.stopImmediatePropagation();}},true);
   el.addEventListener("pointerdown",e=>{if(e.isTrusted)ownPinTrace.downs.push({primary:e.isPrimary,button:e.button});},true);
   el.addEventListener("click",e=>{if(e.isTrusted){ownPinTrace.clicks.push({id:el.dataset.app,name:el.textContent,title:el.title,detail:e.detail});e.preventDefault();e.stopImmediatePropagation();}},true);
 });
 const box=await pin.boundingBox(),point={x:box.x+box.width/2,y:box.y+box.height/2};
 assert.ok(await pin.evaluate((e,p)=>e.contains(document.elementFromPoint(p.x,p.y)),point));
 if(driver==="Space")await p.keyboard.down("Space");else{await p.mouse.move(point.x,point.y);await p.mouse.down();}
 const before=await pin.evaluate(e=>({active:e.matches(":active"),focus:e===document.activeElement,name:e.textContent,title:e.title}));
 assert.ok(before.active&&(driver==="pointer"||before.focus),JSON.stringify(before));
 if(driver==="pointer")assert.deepEqual(await p.evaluate(()=>ownPinTrace.downs),[{primary:true,button:0}]);
 async function update(next,step){
   // Change the sibling catalog metadata without changing its visible width.
   // The same physical pointer must continue to hit the exact current pin.
   const sibling={...second,provider:"Sibling service "+step,revision:"s"+step};
   items=next?[sibling,next]:[sibling];
   const response=p.waitForResponse(r=>r.url().includes("op=snapshot"));channel.app_revision++;
   await p.clock.fastForward(6500);await (await response).finished();
   await p.waitForFunction(names=>{const rows=document.querySelectorAll("#nav .apps-pin");return rows.length===names.length&&[...rows].every((r,i)=>r.dataset.app===names[i].id&&r.textContent===names[i].name&&r.title.includes(names[i].provider));},items.map(({id,name,provider})=>({id,name,provider})));
 }
 const changed={...app,name:"Build review",revision:"r2"};
 await update(mode==="removed"?null:mode==="provider changed"?{...app,provider:"Other Lab",revision:"r2"}:mode==="renamed"||mode==="changed then returned"?changed:app,1);
 if(mode==="changed then returned")await update(app,2);
 const observed=await handle.evaluate((e,point)=>({connected:e.isConnected,active:e.matches(":active"),focus:e===document.activeElement,
   name:e.textContent,title:e.title,rect:e.getBoundingClientRect().toJSON(),hit:e.contains(document.elementFromPoint(point.x,point.y)),hitId:document.elementFromPoint(point.x,point.y)?.closest(".apps-pin")?.dataset.app||null}),point);
 if(driver==="pointer"&&mode!=="removed")assert.ok(observed.connected&&observed.hit,JSON.stringify({width,driver,mode,point,observed}));
 if(driver==="Space")await p.keyboard.up("Space");else await p.mouse.up();
 await p.clock.runFor(34);
 const trace=await p.evaluate(()=>ownPinTrace),clicks=trace.clicks;
 assert.deepEqual(trace.others,[]);
 console.log("PIN_NATIVE_OWN_DESTINATION",JSON.stringify({width,driver,mode,before,observed,clicks}));
 if(mode==="unchanged"){
   assert.ok(observed.connected&&observed.active&&(driver==="pointer"?observed.hit:observed.focus),JSON.stringify(observed));
   assert.equal(clicks.length,1);assert.equal(clicks[0].id,"lab");assert.equal(clicks[0].name,before.name);assert.equal(clicks[0].title,before.title);assert.equal(clicks[0].detail===0,driver==="Space");
 }else{
   if(mode==="removed")assert.equal(observed.connected,false);
   assert.deepEqual(clicks,[],"A changed/removed current destination cannot consume an old press, even if it returns");
 }
 assert.ok(!requests.some(r=>["call","share","vote","respond"].includes(r.action)));assert.deepEqual(writes,[]);
});
