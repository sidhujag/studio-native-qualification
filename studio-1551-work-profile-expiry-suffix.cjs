
for(const width of [320,1180])test("Team profile · Work selected member follows report expiry before delayed read at "+width,async t=>{
 const {p,ready,members,handlers,reads,posts}=await boardDesk(t,width);
 const lead=members.find(m=>m.id==="dev-1"),snapshot=handlers.snapshot;
 lead.activity_status={source:"reported",state:"working",at:now,expires:now+8};
 for(const m of members)if(m!==lead&&m.activity_status?.state==="working")m.activity_status={source:"reported",state:"idle",at:now,expires:now+120};
 const active=members.find(m=>m.id==="com1");active.working=true;active.live=[{label:"In Meet"}];
 await pauseBeforeOpen(p,30);await ready();await p.locator("#workspace-work").press("Enter");
 await p.waitForSelector("#work-back:focus");
 const count=p.locator("#working"),row=p.locator("#timeline [data-member=dev-1]");
 assert.equal(await count.textContent(),"2");assert.match(await count.getAttribute("title"),/1 reported working/);
 await row.press("Enter");await p.waitForSelector("#messages article");
 await p.fill("#draft","Exact Work profile draft");await p.locator("#draft").evaluate(el=>el.setSelectionRange(1,9,"backward"));
 if(!await p.isVisible("#person-more"))await p.locator("#profile-toggle").press("Enter");
 const activity=p.locator("#description .profile-activity"),manager=p.locator("#description [data-manager=eng]");
 await activity.waitFor();assert.match(await activity.innerText(),/Working \(reported\)/);
 await manager.scrollIntoViewIfNeeded();await manager.focus();await p.keyboard.press("Shift+Tab");await p.keyboard.press("Tab");
 const handle=await manager.elementHandle();
 const witness=()=>p.evaluate(async()=>{const e=document.activeElement,r=e.getBoundingClientRect(),{elementPlacement}=await import("/ui.js");return {
   view:!document.getElementById("activity").hidden,member:document.getElementById("person").textContent,
   activity:document.querySelector("#description .profile-activity").textContent,count:document.getElementById("working").textContent,
   focus:e.dataset.manager||e.id,full:elementPlacement(e)?.full??false,
   hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)),
   draft:[document.getElementById("draft").value,document.getElementById("draft").selectionStart,document.getElementById("draft").selectionEnd,document.getElementById("draft").selectionDirection]};
 });
 const before=await witness();assert.ok(before.view&&before.member==="Alex Reed"&&before.focus==="eng"&&before.full&&before.hit,JSON.stringify(before));
 const held=Promise.withResolvers(),started=Promise.withResolvers();t.after(()=>held.resolve());
 handlers.snapshot=async()=>{started.resolve();await held.promise;return {...snapshot(),now:now+5};};
 const readsAt=reads.length,stamp=await p.textContent("#sync");
 await p.clock.fastForward(5200);await started.promise;
 await p.clock.runFor(2799);assert.match(await activity.innerText(),/Working \(reported\)/);await p.clock.runFor(1);
 const after=await witness(),connected=await handle.evaluate(el=>el.isConnected&&el===document.activeElement);
 console.log("WORK_PROFILE_REPORT_EXPIRY",JSON.stringify({width,before,after,connected}));
 assert.equal(after.count,"1");assert.equal(after.member,before.member);assert.ok(after.view&&connected&&after.focus===before.focus&&after.full&&after.hit,JSON.stringify(after));
 assert.deepEqual(after.draft,before.draft);assert.equal(await p.textContent("#sync"),stamp);
 assert.equal(reads.slice(readsAt).filter(op=>op==="snapshot").length,1);assert.ok(posts.every(post=>post.op==="apps"&&post.body.action==="catalog"));
 assert.match(after.activity,/Activity unknown/,"Open Work profile must expire the same known report before a held read resolves.");
 held.resolve();await p.waitForFunction(old=>document.getElementById("sync").textContent!==old,stamp);assert.match(await activity.innerText(),/Activity unknown/);
 lead.activity_status={source:"reported",state:"working",at:now+10,expires:now+130};
 handlers.snapshot=()=>({...snapshot(),now:now+10});await p.clock.fastForward(5200);await activity.filter({hasText:"Working (reported)"}).waitFor();
 assert.equal(await p.textContent("#person"),"Alex Reed");assert.equal(await p.inputValue("#draft"),"Exact Work profile draft");
 assert.ok(posts.every(post=>post.op==="apps"&&post.body.action==="catalog"));
});
