
for(const width of [320,1180])for(const driver of ["Space","pointer"])
for(const mode of ["stationary","sibling count","same head count","new head","removed","newer focus","no inbox"])
test("Inbox held exact current head · "+[width,driver,mode].join(" "),async t=>{
 const {p,open,handlers,posts,reads}=await inboxFixture(t,width);
 // A second owner tab can acknowledge any earlier existing event. Derive
 // each unread head and count from the cursor, as the actual owner inbox does.
 let through=100,otherThrough=97,available=true;
 const events=[101,102],otherEvents=[98,100];
 const unreadHead=(thread,sender,items,cursor)=>{
   const pending=items.filter(id=>id>cursor);return pending.length?{thread,sender,id:Math.max(...pending),kind:"dm",count:pending.length}:null;
 };
 handlers.inbox=()=>{
   if(!available)return undefined;
   const latest=[unreadHead("dm:eng","eng",events,through),unreadHead("dm:coordinator","coordinator",otherEvents,otherThrough)].filter(Boolean).sort((a,b)=>b.id-a.id);
   return {latest,unread:latest.reduce((sum,row)=>sum+row.count,0)};
 };
 const directReads=[],held=Promise.withResolvers(),started=Promise.withResolvers();t.after(()=>held.resolve());
 handlers.messages=async member=>{
   directReads.push(member);started.resolve(member);await held.promise;
   return {member,items:[{id:events.at(-1),member_id:member,body:"Fictional unread source",created_at:now}]};
 };
 await open("/#activity");await pauseAfterSetup(p);
 await p.locator("#open-inbox").press("Enter");
 const inbox=p.locator("#chat-inbox"),row=inbox.locator('[data-thread="dm:eng"]'),neighbor=inbox.locator('[data-thread="dm:coordinator"]'),close=p.locator("#inbox-close");
 await row.locator(".count").filter({hasText:/^2$/}).waitFor();
 await row.evaluate(e=>{e.scrollIntoView({block:"center",behavior:"instant"});e.focus({preventScroll:true});});
 const old=await row.elementHandle(),before=await row.innerText();
 const point=await row.evaluate(async e=>{
   const {elementPlacement}=await import("/ui.js"),r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
   return {x,y,rect:r.toJSON(),full:elementPlacement(e)?.full,hit:e.contains(document.elementFromPoint(x,y)),focus:e===document.activeElement};
 });
 assert.ok(point.full&&point.hit&&point.focus,JSON.stringify(point));
 await p.evaluate(()=>{
   window.inboxExactHeadClicks=[];
   document.addEventListener("click",e=>{
     const row=e.target.closest("#inbox-items button[data-thread]");
     if(e.isTrusted&&row)inboxExactHeadClicks.push(row.dataset.thread);
   },true);
 });
 if(driver==="Space")await p.keyboard.down("Space");
 else{await p.mouse.move(point.x,point.y);await p.mouse.down();}
 if(mode==="newer focus"){
   await close.focus();if(driver==="pointer"){const r=await close.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);}
 }
 if(mode==="sibling count")otherThrough=98;
 if(mode==="same head count"||mode==="newer focus")through=101;
 if(mode==="new head")events.push(103);
 if(mode==="removed")through=102;
 if(mode==="no inbox")available=false;
 const count=reads.filter(op=>op==="snapshot").length,stamp=await p.textContent("#sync");
 const accepted=p.waitForResponse(r=>new URL(r.url()).searchParams.get("op")==="snapshot");
 await p.clock.fastForward(5200);await (await accepted).finished();
 await p.waitForFunction(prior=>document.getElementById("sync").textContent!==prior,stamp);
 if(mode==="same head count"||mode==="newer focus")await row.locator(".count").filter({hasText:/^1$/}).waitFor();
 if(mode==="sibling count")await neighbor.locator(".count").filter({hasText:/^1$/}).waitFor();
 if(mode==="new head")await row.locator(".count").filter({hasText:/^3$/}).waitFor();
 if(mode==="removed")await row.waitFor({state:"detached"});
 if(mode==="no inbox")await inbox.waitFor({state:"hidden"});
 const observed=await old.evaluate(e=>({connected:e.isConnected,active:e===document.activeElement}));
 const after=await row.count()?await row.evaluate((e,point)=>({sameHit:e.contains(document.elementFromPoint(point.x,point.y)),rect:e.getBoundingClientRect().toJSON()}),point):null;
 assert.equal(reads.filter(op=>op==="snapshot").length,count+1);
 assert.deepEqual(directReads,[]);assert.deepEqual(posts,[]);
 const positive=["stationary","sibling count","same head count"].includes(mode);
 if(driver==="Space")await p.keyboard.up("Space");else await p.mouse.up();
 await p.clock.runFor(32);
 const clicks=await p.evaluate(()=>inboxExactHeadClicks);
 console.log("INBOX_EXACT_HEAD_HELD",JSON.stringify({width,driver,mode,through,head:events.at(-1),observed,point,after,clicks,directReads}));
 if(positive){
   assert.ok(observed.connected&&observed.active&&after?.sameHit,JSON.stringify({observed,after,point}));
   assert.deepEqual(after.rect,point.rect);assert.deepEqual(clicks,["dm:eng"]);
   await p.waitForFunction(()=>document.getElementById("person").textContent==="Sam");
   assert.equal(await started.promise,"eng");assert.deepEqual(directReads,["eng"]);
   assert.ok(!await inbox.isVisible());
 }else{
   assert.deepEqual(clicks,[]);assert.deepEqual(directReads,[]);
   if(["new head","removed","no inbox"].includes(mode))assert.equal(observed.connected,false);
   if(mode==="newer focus"||mode==="removed")assert.ok(await close.evaluate(e=>e===document.activeElement));
   assert.equal(await inbox.isVisible(),mode!=="no inbox");
 }
 assert.deepEqual(posts,[]);
});
