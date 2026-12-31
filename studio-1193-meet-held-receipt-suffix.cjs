
// A correlated Live receipt can change on the original owner DM while
// a native press already belongs to its exact, unchanged More actions.
for(const width of [320,1180])for(const driver of ["Space","pointer"])
for(const mode of ["stationary","received","amended ordinary","retired","newer focus"])
test("Meet DM held message actions during receipt · "+width+" "+driver+" "+mode,async t=>{
 const {p,rows,page,reads,posts}=await meetChat(t,{width});
 await pauseAfterSetup(p);
 const message={id:8,member_id:"owner",kind:"message",body:"Keep this synthetic release note.",created_at:now};
 if(mode!=="amended ordinary")message.meet_delivery="pending";
 rows.push(message);
 const accepted=async()=>{
   const prior=reads.filter(op=>op==="messages").length,stamp=await p.textContent("#sync"),
     response=p.waitForResponse(r=>{const q=new URL(r.url()).searchParams;return q.get("op")==="messages"&&q.get("member")==="coordinator"&&!q.has("before");});
   await p.clock.fastForward(4100);await (await response).finished();
   await p.locator("#sync").filter({hasText:"Updated",hasNotText:stamp}).waitFor({state:"attached"});
   assert.equal(reads.filter(op=>op==="messages").length,prior+1);
 };
 await accepted();
 const row=p.locator('#messages article[data-message="8"]'),trigger=row.getByRole("button",{name:"More actions for message 8",exact:true}),
   menu=row.locator(".message-actions"),status=row.locator(".meet-delivery"),draft=p.locator("#draft"),draftText="Keep this next private draft.";
 await trigger.waitFor();
 if(mode==="amended ordinary"){assert.equal(await status.count(),0);assert.equal(await row.locator(".edit-action").count(),1);}
 else{await status.filter({hasText:"Waiting for Live"}).waitFor();assert.equal(await row.locator(".edit-action").count(),0);}
 await draft.fill(draftText);await trigger.scrollIntoViewIfNeeded();await trigger.focus();
 const old=await trigger.elementHandle(),label=await trigger.getAttribute("aria-label");
 const point=await trigger.evaluate(async e=>{const {elementPlacement}=await import("/ui.js"),r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
   return {x,y,full:elementPlacement(e)?.full,hit:e.contains(document.elementFromPoint(x,y)),focus:e===document.activeElement};});
 assert.ok(point.full&&point.hit&&point.focus,JSON.stringify(point));
 await p.evaluate(()=>{
   window.receiptHeldClicks=[];
   document.addEventListener("click",event=>{
     const hit=event.target.closest(".message-more");
     if(event.isTrusted&&hit?.closest("#messages"))receiptHeldClicks.push(hit.closest("article[data-message]")?.dataset.message);
   },true);
 });
 if(driver==="Space")await p.keyboard.down("Space");
 else{await p.mouse.move(point.x,point.y);await p.mouse.down();}
 if(mode==="newer focus"){
   await draft.focus();
   if(driver==="pointer"){const r=await draft.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);}
 }
 if(mode==="received"||mode==="newer focus")message.meet_delivery="received";
 if(mode==="amended ordinary")amendOwnerPost(rows,9,{supersedes:8,reply_to:8,body:"An authorized revised synthetic release note."});
 if(mode==="retired"){
   // The current 40-row page no longer contains either original event.
   rows.splice(0,rows.length,...Array.from({length:40},(_,i)=>({id:9+i,member_id:"coordinator",kind:"message",body:"Later synthetic note "+i,created_at:now+i+1})));
   page.before=9;
 }
 await accepted();
 if(mode==="received"||mode==="newer focus")await status.filter({hasText:"Received by Live"}).waitFor();
 if(mode==="amended ordinary"){await row.getByText("An authorized revised synthetic release note.",{exact:true}).waitFor();assert.equal(await row.locator(".edit-history").count(),1);assert.equal(await status.count(),0);}
 if(mode==="retired"){await row.waitFor({state:"detached"});assert.equal(await trigger.count(),0);}
 const observed=await old.evaluate(e=>({connected:e.isConnected,active:e===document.activeElement}));
 let after;
 if(mode==="stationary"||mode==="received"){
   assert.equal(await trigger.getAttribute("aria-label"),label);
   after=await trigger.evaluate((e,point)=>({sameHit:e.contains(document.elementFromPoint(point.x,point.y)),rect:e.getBoundingClientRect().toJSON()}),point);
 }
 if(driver==="Space")await p.keyboard.up("Space");else await p.mouse.up();
 await p.clock.runFor(32);
 const current={open:await row.locator(".message-actions:popover-open").count(),clicks:await p.evaluate(()=>receiptHeldClicks),observed,point,after};
 console.log("MEET_RECEIPT_HELD_ACTION",JSON.stringify({width,driver,mode,current}));
 const opened=mode==="stationary"||mode==="received";
 assert.equal(current.open,opened?1:0,JSON.stringify(current));assert.deepEqual(current.clicks,opened?["8"]:[]);
 if(opened){
   assert.ok(observed.connected&&observed.active&&after.sameHit,JSON.stringify(current));
   const action=menu.getByRole("menuitem",{name:"Quote in chat",exact:true});
   assert.ok(await action.evaluate(e=>{const r=e.getBoundingClientRect();return e===document.activeElement&&e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));}));
   assert.equal(await row.locator(".edit-action").count(),0);
   await p.keyboard.press("Escape");assert.ok(await trigger.evaluate(e=>e===document.activeElement));
 }else{
   if(mode==="amended ordinary"||mode==="retired")assert.equal(observed.connected,false);
   if(mode==="newer focus")assert.ok(await draft.evaluate(e=>e===document.activeElement));
 }
 assert.equal(await draft.inputValue(),draftText);assert.deepEqual(posts,[]);
});
