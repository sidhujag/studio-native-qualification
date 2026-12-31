
// A current unread badge is passive metadata, not the destination of a
// native activation already assigned to the exact direct thread button.
for(const width of [320,1180])for(const driver of ["Space","pointer"])
for(const mode of ["stationary","unread","changed presentation","removed","newer focus"])
test("Chats rail held unread control · "+width+" "+driver+" "+mode,async t=>{
 const {p,start,handlers,reads,posts}=await chatDesk(t,width);
 const roster=handlers.snapshot().members,member=roster.find(m=>m.id==="eng");
 let head={thread:"dm:eng",id:102,title:member.name,sender:"eng",count:1,kind:"dm"};
 handlers.inbox=()=>({unread:head?.count||0,latest:head?[head]:[]});
 const target=p.locator('#rail-dms [data-thread="dm:eng"]'),search=p.locator("#rail-search");
 const requested=[],held=Promise.withResolvers(),started=Promise.withResolvers();t.after(()=>held.resolve());
 handlers.messages=async id=>{requested.push(id);started.resolve(id);await held.promise;return {member:id,items:[{id:head?.id||102,member_id:id,body:"Synthetic unread note",created_at:now}]};};
 await start();await pauseAfterSetup(p);await target.getByText("1",{exact:true}).waitFor();
 await target.scrollIntoViewIfNeeded();await target.focus();
 const original=await target.elementHandle(),label=await target.getAttribute("aria-label");
 const point=await target.evaluate(async e=>{const a=(await import("/ui.js")).elementPlacement(e),r=a.rect,x=r.x+r.width/2,y=r.y+r.height/2;return {x,y,full:a.full,hit:e.contains(document.elementFromPoint(x,y)),focus:e===document.activeElement};});
 assert.ok(point.full&&point.hit&&point.focus,JSON.stringify(point));assert.match(label,/, 1 unread$/);
 await p.evaluate(()=>{window.railHeldUnreadClicks=[];document.addEventListener("click",event=>{const b=event.target.closest("#rail-dms button[data-thread]");if(event.isTrusted&&b)railHeldUnreadClicks.push(b.dataset.thread);},true);});
 if(driver==="Space")await p.keyboard.down("Space");else{await p.mouse.move(point.x,point.y);await p.mouse.down();}
 if(mode==="newer focus"){await search.focus();if(driver==="pointer"){const r=await search.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);}}
 if(mode==="unread"||mode==="newer focus")head={...head,id:103,count:2};
 if(mode==="changed presentation"){member.role="Reviewer";head={...head,id:103,count:2};}
 if(mode==="removed"){roster.splice(roster.indexOf(member),1);head=null;}
 const stamp=await p.textContent("#sync");
 await p.clock.fastForward(5200);await p.waitForFunction(prior=>document.getElementById("sync").textContent!==prior,stamp);
 if(mode==="unread"||mode==="newer focus"||mode==="changed presentation")await target.getByText("2",{exact:true}).waitFor();
 if(mode==="removed")await target.waitFor({state:"detached"});
 if(mode==="changed presentation")assert.match(await target.getAttribute("title"),/Reviewer/);
 const old=await original.evaluate(e=>({connected:e.isConnected,active:e===document.activeElement}));
 let after;
 if(mode==="stationary"||mode==="unread")after=await target.evaluate((e,point)=>({sameHit:e.contains(document.elementFromPoint(point.x,point.y)),rect:e.getBoundingClientRect().toJSON()}),point);
 const positive=mode==="stationary"||mode==="unread";
 const read=positive?p.waitForRequest(r=>{const q=new URL(r.url()).searchParams;return q.get("op")==="messages"&&q.get("member")==="eng";}).catch(()=>null):null;
 if(driver==="Space")await p.keyboard.up("Space");else await p.mouse.up();
 await p.clock.runFor(32);
 const clicks=await p.evaluate(()=>railHeldUnreadClicks);
 console.log("RAIL_HELD_UNREAD",JSON.stringify({width,driver,mode,old,point,after,clicks,requested,person:await p.textContent("#person")}));
 assert.deepEqual(clicks,positive?["dm:eng"]:[]);
 if(positive){
   assert.ok(old.connected&&old.active&&after.sameHit,JSON.stringify({old,point,after}));
   await p.waitForFunction(()=>document.getElementById("person").textContent==="Sam");
   // The exact read is held, so no actual unread receipt can be sent.
   assert.ok(await read);assert.equal(await started.promise,"eng");
   assert.deepEqual(requested,["eng"]);
 }else{
   if(mode==="changed presentation"||mode==="removed")assert.equal(old.connected,false);
   if(mode==="newer focus")assert.ok(await search.evaluate(e=>e===document.activeElement));
   assert.deepEqual(requested,[]);
 }
 assert.ok(!reads.includes("conversation"));assert.deepEqual(posts,[]);
});

for(const width of [320,1180])test("Chats rail unread badge · same exact DM and channel through appearance, cap and removal "+width,async t=>{
 const {p,start,handlers,reads,posts}=await chatDesk(t,width);
 let snapshot={unread:0,latest:[]};handlers.inbox=()=>snapshot;
 await start();await pauseAfterSetup(p);
 const targets=[p.locator('#rail-dms [data-thread="dm:eng"]'),p.locator('#rail-channels [data-thread="group:7"]')],titles=["Sam","Wallet beta"];
 const saved=await Promise.all(targets.map(row=>row.elementHandle()));
 await targets[0].focus();
 let badges=[];
 for(const [i,count] of [1,2,100,101,0].entries()){
   snapshot={unread:count*2,latest:count?[
     {thread:"dm:eng",id:200+i*200,title:titles[0],sender:"eng",count,kind:"dm"},
     {thread:"group:7",id:199+i*200,title:titles[1],sender:"eng",count,kind:"mention"}]:[]};
   const stamp=await p.textContent("#sync");await p.clock.fastForward(5200);
   await p.waitForFunction(prior=>document.getElementById("sync").textContent!==prior,stamp);
   for(const [j,row] of targets.entries()){
     const label=count?titles[j]+", "+(count>99?"99+":count)+" unread":titles[j],badge=row.locator(".count");
     await p.getByRole("button",{name:label,exact:true}).waitFor();
     assert.equal(await row.getAttribute("aria-label"),count?label:null);
     assert.equal(await saved[j].evaluate(el=>el.isConnected),true);
     assert.ok(await row.evaluate((el,old)=>el===old,saved[j]));
     if(count){
       assert.equal(await badge.innerText(),count>99?"99+":String(count));
       if(!i)badges[j]=await badge.elementHandle();
       else assert.ok(await badge.evaluate((el,old)=>el===old,badges[j]));
     }else{
       assert.equal(await badge.count(),0);assert.equal(await badges[j].evaluate(el=>el.isConnected),false);
     }
   }
   assert.ok(await saved[0].evaluate(el=>el===document.activeElement));
 }
 assert.ok(!reads.includes("messages")&&!reads.includes("conversation"));assert.deepEqual(posts,[]);
});
