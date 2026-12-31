
// A task reached through Knowledge is the same current Tasks destination
// as the rail shortcut. Exercise only real mounted navigation and fictional
// read-only fixtures; pause scheduled refreshes before the handoff.
for(const width of [320,1180])for(const mode of ["blank","selected","refused discussion draft"])
test("Chats rail · Knowledge task exact current destination "+width+" "+mode,async t=>{
 const refused=mode==="refused discussion draft",blank=mode==="blank";
 const desk=refused?await channelFixture(t,width):await chatDesk(t,width);
 const {p,handlers,user,reads,posts}=desk;
 const item={key:"method:2",kind:"method",title:"Fictional linked release reference",byline:"Alex Reed",timestamp:now-40,summary:"Read the exact linked task.",scope:"Studio",status:"local",revision:1,task_key:"peer:31",body:"Fictional reference evidence.",checks:0,uses:0,evidence:[]};
 handlers.knowledge=(_member,_before,_job,q)=>q.has("item")?{item}:{items:[item],before:"",total:1,disputed:0};
 handlers.inbox=()=>({unread:1,latest:[{thread:"decision:13",id:20,kind:"decision",sender:"eng",title:"Fictional current decision",count:1}]});
 let selected=refused?"group:4":"group:7";
 const taskReads=[];
 if(refused){
   user.conversations=true;handlers.conversations=()=>({channels:[{id:4,title:"Launch",updated_at:now}],recent:["eng"],before:null});
   handlers.worklog=(_a,_b,_c,q)=>{taskReads.push(q.get("item"));return {items:[],names:{},now};};
   await desk.enter();
 }else{
   const worklog=handlers.worklog;handlers.worklog=(...args)=>{taskReads.push(args[3].get("item"));return worklog(...args);};
   await desk.start();if(!blank){await p.locator(desk.channel).press("Enter");await p.waitForSelector("#messages article");}
 }
 const rail=p.locator("#chat-rail"),shortcut=p.locator("#rail-knowledge"),top=p.locator("#top-knowledge");
 if(!await rail.isVisible())await p.locator("#rail-toggle").press("Enter");
 const thread=p.locator('#rail-channels [data-thread="'+selected+'"]');await thread.waitFor();
 const readMarker=()=>p.evaluate(()=>{
   const root=document.getElementById("chat-rail"),shortcuts=[document.getElementById("rail-inbox"),document.getElementById("rail-tasks")];
   const threads=[...root.querySelectorAll("[data-thread]")];
   return {rail:!root.hidden,board:document.getElementById("rail-board").hasChildNodes(),
     visual:[...shortcuts.filter(b=>b.classList.contains("current")).map(b=>b.id),...threads.filter(b=>b.getAttribute("aria-current")==="true").map(b=>b.dataset.thread)],
     aria:[...shortcuts,...threads].filter(b=>b.getAttribute("aria-current")==="true").map(b=>b.dataset.thread||b.id)};
 });
 const before=await readMarker(),expected=blank?(width<860?[]:["rail-inbox"]):[selected];
 assert.deepEqual(before.visual,expected);assert.deepEqual(before.aria,expected);
 if(!blank&&width<860)await p.locator("#rail-close").press("Enter");
 if(refused){
   await p.locator("#messages .thread-summary").first().press("Enter");await p.locator("#discussion-draft").waitFor();
   await p.locator("#discussion-draft").fill("Keep this exact fictional draft.");
 }
 await (blank?shortcut:top).press("Enter");
 await p.locator('#knowledge [data-item="method:2"]').press("Enter");
 const detail=p.locator("#knowledge-detail");await detail.getByRole("heading",{name:item.title,exact:true}).waitFor();
 await pauseAfterSetup(p);
 const priorPosts=posts.length,priorReads=taskReads.length,route=await p.evaluate(()=>location.hash);
 await detail.getByRole("button",{name:"Open task",exact:true}).press("Enter");
 if(refused){
   await p.waitForFunction(()=>document.querySelector("#knowledge .kb-feedback")?.textContent.includes("Finish the current action"));
   assert.ok(await p.locator("#knowledge").evaluate(e=>e.open));
   assert.equal(await p.inputValue("#discussion-draft"),"Keep this exact fictional draft.");
   assert.equal(taskReads.length,priorReads);
   const after=await readMarker();assert.deepEqual(after.visual,expected);assert.deepEqual(after.aria,expected);
   console.log("KNOWLEDGE_TASK_RAIL",JSON.stringify({width,mode,before,after,route}));
 }else{
   const title=p.locator((blank?"#rail-board":"#side-work")+" .task-title");await title.waitFor();
   assert.equal(await title.innerText(),"Check the wallet upgrade");
   await p.waitForSelector("#knowledge",{state:"hidden"});
   assert.deepEqual(taskReads.slice(priorReads),["peer:31"]);
   const immediate=await readMarker();
   if(width<860&&blank&&!await rail.isVisible())await p.locator("#rail-back").press("Enter");
   if(width<860&&!blank&&!await rail.isVisible())await p.locator("#rail-toggle").press("Enter");
   const after=await readMarker(),final=blank?["rail-tasks"]:[selected];
   console.log("KNOWLEDGE_TASK_RAIL",JSON.stringify({width,mode,before,immediate,after,route,taskReads}));
   if(width>=860){assert.deepEqual(immediate.visual,final);assert.deepEqual(immediate.aria,final);}
   assert.deepEqual(after.visual,final);assert.deepEqual(after.aria,final);
   if(blank)assert.ok(after.board);
 }
 assert.equal(await p.evaluate(()=>location.hash),route);
 assert.equal(posts.length,priorPosts);
});
