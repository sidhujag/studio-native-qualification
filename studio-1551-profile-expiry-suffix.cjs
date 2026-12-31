
for(const width of [320,1180])for(const mode of ["visible","visibility return"])
test("Team profile · known report expiry during delayed read "+mode+" at "+width,async t=>{
 const {p,ready,members,handlers,reads,posts}=await boardDesk(t,width);
 const lead=members.find(m=>m.id==="eng"),snapshot=handlers.snapshot;
 lead.activity_status={source:"reported",state:"working",at:now,expires:now+8};
 for(const m of members)if(m!==lead&&m.activity_status?.state==="working")m.activity_status={source:"reported",state:"idle",at:now,expires:now+120};
 const active=members.find(m=>m.id==="com1");active.working=true;active.live=[{label:"In Meet"}];
 await pauseBeforeOpen(p,30);await ready();await p.locator("#team-people").press("Enter");
 const row=p.locator("#people [data-member=eng]"),other=p.locator("#people [data-member=com1]");
 assert.equal(await row.locator(".time").innerText(),"Working (reported)");
 await row.press("Enter");await p.waitForSelector("#messages article");
 await p.fill("#draft","Independent profile draft");await p.locator("#draft").evaluate(el=>el.setSelectionRange(1,9,"backward"));
 if(!await p.isVisible("#person-more"))await p.locator("#profile-toggle").press("Enter");
 const activity=p.locator("#description .profile-activity"),manager=p.locator("#description [data-manager=coordinator]");
 await activity.waitFor();assert.match(await activity.innerText(),/Working \(reported\)/);
 await manager.scrollIntoViewIfNeeded();await manager.focus();await p.keyboard.press("Shift+Tab");await p.keyboard.press("Tab");
 const handle=await manager.elementHandle();
 const witness=()=>p.evaluate(async()=>{const e=document.activeElement,r=e.getBoundingClientRect(),{elementPlacement}=await import("/ui.js");return {
    member:document.getElementById("person").textContent,activity:document.querySelector("#description .profile-activity").textContent,
    row:document.querySelector("#people [data-member=eng] .time").textContent,
    tracked:document.querySelector("#people [data-member=com1] .time").textContent,
    count:document.querySelector("#team-working .team-activity").textContent,focus:e.dataset.manager||e.id,
    full:elementPlacement(e)?.full??false,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)),
    draft:[document.getElementById("draft").value,document.getElementById("draft").selectionStart,document.getElementById("draft").selectionEnd,document.getElementById("draft").selectionDirection]};
 });
 const before=await witness();assert.ok(before.focus==="coordinator"&&before.full&&before.hit,JSON.stringify(before));
 assert.equal(before.member,"Sam");assert.match(before.activity,/Working \(reported\)/);
 const held=Promise.withResolvers(),started=Promise.withResolvers();t.after(()=>held.resolve());
 handlers.snapshot=async()=>{started.resolve();await held.promise;return {...snapshot(),now:now+5};};
 const readsAt=reads.length,stamp=await p.textContent("#sync");
 if(mode==="visible"){
   await p.clock.fastForward(5200);await started.promise;
   assert.match(await activity.innerText(),/Working \(reported\)/);
   await p.clock.runFor(2799);assert.match(await activity.innerText(),/Working \(reported\)/);
   await p.clock.runFor(1);
 }else{
   await p.evaluate(()=>{Object.defineProperty(document,"hidden",{value:true,configurable:true});document.dispatchEvent(new Event("visibilitychange"));});
   await p.clock.fastForward(8000);
   assert.equal(reads.slice(readsAt).filter(op=>op==="snapshot").length,0);
   await p.evaluate(()=>{Object.defineProperty(document,"hidden",{value:false,configurable:true});document.dispatchEvent(new Event("visibilitychange"));});
   await started.promise;
 }
 const after=await witness(),connected=await handle.evaluate(el=>el.isConnected&&el===document.activeElement);
 console.log("PROFILE_REPORT_EXPIRY",JSON.stringify({width,mode,before,after,connected}));
 assert.equal(after.row,"Activity unknown");assert.equal(after.tracked,"In Meet");assert.doesNotMatch(after.count,/reported working/);
 assert.equal(after.member,before.member);assert.ok(connected&&after.focus===before.focus&&after.full&&after.hit,JSON.stringify(after));
 assert.deepEqual(after.draft,before.draft);assert.equal(await p.textContent("#sync"),stamp);
 assert.equal(reads.slice(readsAt).filter(op=>op==="snapshot").length,1);assert.ok(posts.every(post=>post.op==="apps"&&post.body.action==="catalog"));
 assert.match(after.activity,/Activity unknown/,"Open current profile must expire the same known report before a held read resolves.");
 held.resolve();await p.waitForFunction(old=>document.getElementById("sync").textContent!==old,stamp);
 assert.match(await activity.innerText(),/Activity unknown/);
 lead.activity_status={source:"reported",state:"working",at:now+10,expires:now+130};
 handlers.snapshot=()=>({...snapshot(),now:now+10});await p.clock.fastForward(5200);
 await activity.filter({hasText:"Working (reported)"}).waitFor();
 assert.equal(await p.textContent("#person"),"Sam");assert.equal(await p.inputValue("#draft"),"Independent profile draft");
 assert.ok(posts.every(post=>post.op==="apps"&&post.body.action==="catalog"));
});

for(const width of [320,1180])test("Team profile · private report never becomes viewer activity at "+width,async t=>{
 const {p,open,handlers,reads,posts}=await portal(t,{role:"viewer",width});
 const person=handlers.snapshot().members.find(m=>m.id==="eng");
 Object.assign(person,{independent:true,working:false,activity_status:{source:"reported",state:"working",at:now,expires:now+8}});
 await pauseBeforeOpen(p,30);await open();await p.locator("#team-people").press("Enter");
 const row=p.locator("#people [data-member=eng]");assert.doesNotMatch(await row.locator(".time").innerText(),/reported|Activity unknown/);
 await row.press("Enter");await p.waitForSelector("#detail[open].view-only");
 const activity=p.locator("#description .profile-activity");await activity.waitFor();
 assert.doesNotMatch(await activity.innerText(),/reported|Activity unknown/);
 assert.deepEqual([...new Set(reads)].sort(),["session","snapshot"]);assert.deepEqual(posts,[]);
});
