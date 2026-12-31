
for(const width of [320,1180])for(const driver of ["Space","pointer"])
for(const surface of ["member","channel"])for(const mode of ["stationary","sibling","changed","removed","newer focus"])
test("Participant directory held exact navigation · "+[width,driver,surface,mode].join(" "),async t=>{
 const p=await mount(t,width,undefined,{height:600,mouse:true}),list=p.locator(".ph-list"),main=p.locator(".ph-main"),side=p.locator(".ph-side");
 const key=surface==="member"?"member:ana":"channel:2",row=list.locator('[data-anchor="'+key+'"]'),search=p.getByRole("searchbox");
 await menu(p,width);await row.waitFor();
 await p.waitForFunction(()=>{
   const root=document.querySelector("#participant-home"),pane=document.querySelector(".ph-list"),header=document.querySelector("body > header");
   const top=Math.ceil(root.getBoundingClientRect().top+scrollY),r=pane.getBoundingClientRect();
   const mark=JSON.stringify([top,r.top,r.bottom,pane.clientHeight,header.getBoundingClientRect().height]),previous=window.heldDirectoryLayout;
   window.heldDirectoryLayout={mark,frames:previous?.mark===mark?previous.frames+1:1};
   return root.style.getPropertyValue("--ph-top")===top+"px"&&r.height>0&&header.getClientRects().length&&window.heldDirectoryLayout.frames>=3;
 });
 await row.evaluate(el=>{el.scrollIntoView({block:"center",behavior:"instant"});el.focus({preventScroll:true});});
 const old=await row.elementHandle(),before=await row.innerText();
 const point=await row.evaluate(async el=>{
   const {elementPlacement}=await import("/ui.js"),r=el.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
   return {x,y,rect:r.toJSON(),full:elementPlacement(el)?.full,hit:el.contains(document.elementFromPoint(x,y)),focus:el===document.activeElement};
 });
 assert.ok(point.full&&point.hit&&point.focus,JSON.stringify(point));
 const originalHeading=await main.locator("#ph-current").textContent();
 assert.equal(originalHeading,"# Release planning");
 await p.evaluate(()=>{
   fixture.calls.length=0;window.heldDirectoryClicks=[];
   document.addEventListener("click",event=>{
     const target=event.target.closest(".ph-list [data-anchor]");
     if(event.isTrusted&&target)heldDirectoryClicks.push(target.dataset.anchor);
   },true);
 });
 if(driver==="Space")await p.keyboard.down("Space");
 else{await p.mouse.move(point.x,point.y);await p.mouse.down();}
 if(mode==="newer focus"){
   await search.focus();
   if(driver==="pointer"){const r=await search.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);}
 }
 await p.evaluate(async ({mode,surface})=>{
   const sibling=fixture.info.members.find(m=>m.id==="kai");
   if(mode==="sibling"||mode==="newer focus")sibling.role="Reviewer";
   if(mode==="changed"){
     if(surface==="member")fixture.info.members.find(m=>m.id==="ana").role="Updated role";
     else fixture.info.channels.find(c=>c.id===2).title="Updated Design";
   }
   if(mode==="removed"){
     if(surface==="member")fixture.info.members.splice(fixture.info.members.findIndex(m=>m.id==="ana"),1);
     else fixture.info.channels.splice(fixture.info.channels.findIndex(c=>c.id===2),1);
   }
   await home.refresh();
 },{mode,surface});
 if(mode==="sibling"||mode==="newer focus")assert.match(await list.locator('[data-anchor="member:kai"]').innerText(),/Reviewer/);
 if(mode==="changed")assert.match(await row.innerText(),surface==="member"?/Updated role/:/Updated Design/);
 if(mode==="removed")await row.waitFor({state:"detached"});
 const observed=await old.evaluate(el=>({connected:el.isConnected,active:el===document.activeElement}));
 const after=await row.count()?await row.evaluate((el,point)=>({sameHit:el.contains(document.elementFromPoint(point.x,point.y)),rect:el.getBoundingClientRect().toJSON()}),point):null;
 const priorReads=await p.evaluate(()=>fixture.calls.length);
 if(driver==="Space")await p.keyboard.up("Space");else await p.mouse.up();
 const clicks=await p.evaluate(()=>heldDirectoryClicks);
 console.log("PARTICIPANT_DIRECTORY_HELD",JSON.stringify({width,driver,surface,mode,key,observed,point,after,clicks}));
 const opened=mode==="stationary"||mode==="sibling";
 if(opened){
   assert.ok(observed.connected&&observed.active&&after?.sameHit,JSON.stringify({observed,after,point}));
   assert.deepEqual(after.rect,point.rect);assert.deepEqual(clicks,[key]);
   if(surface==="member")await side.getByRole("heading",{name:"Ana Cruz",exact:true}).waitFor();
   else await main.getByRole("heading",{name:"# Design",exact:true}).waitFor();
   const reads=await p.evaluate(n=>fixture.calls.slice(n),priorReads);
   if(surface==="member")assert.deepEqual(reads,[]);
   else assert.deepEqual(reads.map(r=>[r.op,new URLSearchParams(r.query).get("member")]),[["channel-read","group:2"]]);
 }else{
   assert.deepEqual(clicks,[]);
   assert.equal(await main.locator("#ph-current").textContent(),originalHeading);
   assert.equal(await side.getByRole("heading",{name:"Ana Cruz",exact:true}).count(),0);
   assert.deepEqual(await p.evaluate(n=>fixture.calls.slice(n),priorReads),[]);
   if(mode==="changed"||mode==="removed")assert.equal(observed.connected,false);
   if(mode==="newer focus"||mode==="removed")assert.ok(await search.evaluate(el=>el===document.activeElement));
 }
 assert.equal(await p.evaluate(()=>fixture.calls.filter(r=>r.op==="channel-list").length),1);
 await noParticipantWrites(p);
});
