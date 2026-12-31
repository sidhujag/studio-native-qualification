
for(const width of [1180,1320])for(const mode of ["unchanged"])
test("Knowledge disputes · native settled alternate exact reader "+width+" "+mode,async t=>{
 const {p,open,handlers,user,posts}=await portal(t,{width,wheel:true});
 await p.setViewportSize({width,height:700});
 Object.assign(user,{conversations:true,briefing:true});
 handlers.inbox=()=>({unread:0,latest:[]});handlers.briefing=()=>({items:[],threads:[],retired:[]});
 const first={key:"method:201",kind:"method",title:"First fictional reference",byline:"Fictional author",timestamp:now-40,
  summary:"First reading context",scope:"Studio",status:"contested",revision:1,citation:"method:201 · First fictional reference",checks:0,uses:0,
  body:Array.from({length:80},(_,i)=>"First reading line "+String(i).padStart(2,"0")+".").join("\n"),evidence:[]};
 const second={...first,key:"method:202",title:"Another fictional reference",summary:"Another reading context",citation:"method:202 · Another fictional reference",
  body:"Read the other report.",evidence:[{title:"Other report",body:"Other fictional evidence.",result:"pass",byline:"Reviewer",timestamp:now-10,independent:false}]};
 const A=Promise.withResolvers(),B=Promise.withResolvers(),aStarted=Promise.withResolvers(),bStarted=Promise.withResolvers(),calls=[];
 handlers.knowledge=(_a,_b,_c,q)=>{
   const id=q.get("item");calls.push(id||q.get("kind")||"list");
   if(id===first.key&&mode==="pending"){aStarted.resolve();return A.promise;}
   if(id===second.key){bStarted.resolve();return B.promise;}
   if(id===first.key)return {item:first};
   return {items:[first,second],before:"",total:2,disputed:2};
 };
 t.after(()=>{A.resolve({item:first});B.resolve({item:second});});
 await open("/#activity");await p.locator("#open-knowledge").press("Enter");
 const box=p.locator("#knowledge"),a=box.locator('[data-item="'+first.key+'"]'),b=box.locator('[data-item="'+second.key+'"]'),
       row=b.locator(".."),issues=box.locator("#knowledge-issues"),detail=box.locator("#knowledge-detail"),back=box.locator("#knowledge-back");
 await a.waitFor();await issues.press("Enter");await a.waitFor();
 await a.press("Enter");
 if(mode==="pending"){
   await aStarted.promise;await detail.getByText("Opening…",{exact:true}).waitFor();
 }else await detail.locator("h3").getByText(first.title,{exact:true}).waitFor();
 assert.equal(await a.getAttribute("aria-current"),"true");assert.ok(await b.isVisible());
 const old=await (mode==="pending"?detail.locator(".kb-info"):detail.locator(".kb-text")).elementHandle();
 if(mode!=="pending"){
   await detail.evaluate(e=>{
     window.disputeNativeMotion={wheel:[],scroll:[],ends:[],initial:e.scrollTop,target:Math.min(e.scrollTop+450,e.scrollHeight-e.clientHeight),hasEnd:"onscrollend" in e};
     e.addEventListener("wheel",v=>disputeNativeMotion.wheel.push({trusted:v.isTrusted,delta:v.deltaY,y:e.scrollTop}),{passive:true});
     e.addEventListener("scroll",v=>disputeNativeMotion.scroll.push({trusted:v.isTrusted,y:e.scrollTop}),{passive:true});
     e.addEventListener("scrollend",v=>disputeNativeMotion.ends.push({trusted:v.isTrusted,y:e.scrollTop}),{passive:true});
   });
   const r=await detail.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);await p.mouse.wheel(0,450);
   await p.waitForFunction(()=>{
     const e=document.getElementById("knowledge-detail"),m=disputeNativeMotion;
     return m.wheel.some(v=>v.trusted&&v.delta>0)&&e.scrollTop===m.target&&
       (!m.hasEnd||m.ends.some(v=>v.trusted&&v.y===m.target));
   },null,{polling:20});
 }
 const action=row.getByRole("button",{name:"Evidence",exact:true});await action.focus();await p.keyboard.press("Shift+Tab");await p.keyboard.press("Tab");
 assert.ok(await action.evaluate(async e=>{const {elementPlacement}=await import("/ui.js"),r=e.getBoundingClientRect();return e===document.activeElement&&e.matches(":focus-visible")&&elementPlacement(e)?.full&&e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));}));
 await p.keyboard.press("Enter");await bStarted.promise;
 if(mode==="newer"){
   // Reach another selected reader's Back command using native navigation
   // without opening either source or taking a new data action.
   for(let i=0;i<35&&!await back.evaluate(e=>e===document.activeElement);i++)await p.keyboard.press("Shift+Tab");
   assert.ok(await back.evaluate(e=>e===document.activeElement&&e.matches(":focus-visible")));
 }
 const exactGeometry=()=>detail.evaluate(e=>{
   const body=e.querySelector(".kb-text"),n=body?.firstChild,clip=e.getBoundingClientRect(),q=new Range(),lines=[];
   if(n?.nodeType===Node.TEXT_NODE)for(const m of n.data.matchAll(/First reading line \d+\./g)){
     q.setStart(n,m.index);q.setEnd(n,m.index+m[0].length);const r=q.getBoundingClientRect();
     if(r.bottom>clip.top&&r.top<clip.bottom)lines.push([m[0],r.top-clip.top,r.bottom-clip.top]);
   }
   return {y:e.scrollTop,active:document.activeElement.id||document.activeElement.textContent,title:e.querySelector("h3")?.textContent||"",selected:e.closest("dialog").classList.contains("kb-selected"),lines};
 });
 const before=await exactGeometry();assert.ok(before.lines.length>0);
 assert.ok(before.selected&&(mode==="pending"?before.y===0:before.y>=400),JSON.stringify(before));
 B.resolve({item:{...second,status:mode==="unchanged"?"contested":"proven"}});
 if(mode==="unchanged")await row.getByText("Other fictional evidence.",{exact:true}).waitFor();
 else await box.locator("#knowledge-status").getByText("This entry is no longer disputed.",{exact:true}).waitFor({state:"attached"});
 const after=await exactGeometry();
 const connected=await old.evaluate(e=>e.isConnected);
 const motion=await p.evaluate(()=>disputeNativeMotion);console.log("KNOWLEDGE_ALTERNATE_SETTLED_DISPUTE",JSON.stringify({width,mode,before,after,connected,calls,motion}));
 assert.ok(after.selected&&connected,JSON.stringify({before,after,connected}));
 assert.equal(await a.getAttribute("aria-current"),"true");assert.equal(after.y,before.y);assert.deepEqual(after.lines,before.lines);assert.equal(after.y,motion.target);
 if(mode==="pending"){
   assert.equal(after.title,"");A.resolve({item:first});await detail.locator("h3").getByText(first.title,{exact:true}).waitFor();
 }else assert.equal(after.title,first.title);
 if(mode==="unchanged"){
   assert.equal(await b.count(),1);assert.ok(await action.evaluate(e=>e===document.activeElement));
   assert.match(await box.locator("#knowledge-summary").textContent(),/^2 results/);
 }else{
   assert.equal(await b.count(),0);assert.match(await box.locator("#knowledge-summary").textContent(),/^1 result/);
   assert.ok(await (mode==="newer"?back:issues).evaluate(e=>e===document.activeElement));
 }
 assert.deepEqual(calls,["list","contested",first.key,second.key]);assert.deepEqual(posts,[]);
});
