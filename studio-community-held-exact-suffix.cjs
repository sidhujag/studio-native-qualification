
for(const width of [320,1180])for(const driver of ["Space","pointer"])
for(const mode of ["stationary","sibling","changed","removed","newer"])
test("Community held exact owner revocation · "+width+" "+driver+" "+mode,async t=>{
 const {p,user,handlers,open,posts,reads}=await portal(t,{width});user.community=true;
 const make=(id,n)=>({id,label:"Fictional project "+id,kind:"general",brief:"Fictional owner notes "+id,start:now-100,initial_end:now+604700,end:now+1209500,evidence:[],members:[{id:n,state:"active",revision:2,credit:"Reader",first_action:now-40,returned:0,posts:[{id:n*10,ticket:n,kind:"question",body:"Fictional question "+id,state:"pending",reply:"",source:"",created:now-30}]}]});
 const projects=[make("first",1),make("second",2)],fresh=()=>({owner:true,can_invite:true,now,projects});
 handlers.community=fresh;
 await p.setViewportSize({width,height:340});await pauseBeforeOpen(p,2);await open("/#activity");await p.click("#community > summary");
 const panel=p.locator("#community-panel"),first=panel.locator('[data-project="first"]'),second=panel.locator('[data-project="second"]');
 const summary=first.locator(":scope > summary"),outside=p.locator("#work-back");
 await summary.click();await second.locator(":scope > summary").click();
 const target=first.getByRole("button",{name:"Remove participant",exact:true}),prior=first.getByRole("button",{name:"Share reply",exact:true});
 await prior.focus();await p.keyboard.press("Tab");
 assert.ok(await target.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")));
 await target.evaluate(el=>el.scrollIntoView({block:"center",behavior:"instant"}));
 const old=await target.elementHandle(),label=await target.getAttribute("aria-description");
 const point=await target.evaluate(async el=>{
   const {elementPlacement}=await import("/ui.js"),r=el.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
   return {x,y,rect:r.toJSON(),full:elementPlacement(el)?.full,hit:el.contains(document.elementFromPoint(x,y)),focus:el===document.activeElement};
 });
 assert.ok(point.full&&point.hit&&point.focus,JSON.stringify(point));
 assert.equal(label,"Contributor #1 · Project first · Fictional project first");
 const prompts=[];p.on("dialog",async d=>{prompts.push({type:d.type(),message:d.message()});await d.dismiss();});
 await p.evaluate(()=>{
   window.communityHeldActionClicks=[];
   document.addEventListener("click",e=>{
     const target=e.target.closest("button");
     if(e.isTrusted&&target?.closest("#community-panel"))communityHeldActionClicks.push({
       project:target.closest("[data-project]")?.dataset.project,label:target.textContent,context:target.getAttribute("aria-description")
     });
   },true);
 });
 if(driver==="Space")await p.keyboard.down("Space");
 else{await p.mouse.move(point.x,point.y);await p.mouse.down();}
 if(mode==="newer"){
   await outside.focus();assert.ok(await outside.evaluate(el=>el===document.activeElement));
   if(driver==="pointer"){const r=await outside.boundingBox();await p.mouse.move(r.x+r.width/2,r.y+r.height/2);}
 }
 if(mode!=="stationary"){
   const other=projects[1].members[0];other.posts.push({id:21,ticket:3,kind:"question",state:"pending",body:"New fictional question",reply:"",source:"",created:now-1});other.revision++;
 }
 if(mode==="changed"){
   const member=projects[0].members[0];member.posts.push({id:11,ticket:4,kind:"question",state:"pending",body:"Another current question",reply:"",source:"",created:now});member.revision++;
 }
 if(mode==="removed")projects[0].members=[];
 const count=reads.filter(op=>op==="community").length;
 await passiveCommunityPulse(p);
 if(mode!=="stationary")await second.getByText("New fictional question",{exact:true}).waitFor();
 if(mode==="changed")await first.getByText("Another current question",{exact:true}).waitFor();
 if(mode==="removed")await target.waitFor({state:"detached"});
 assert.equal(reads.filter(op=>op==="community").length,count+1);
 const observed=await old.evaluate(el=>({connected:el.isConnected,active:el===document.activeElement}));
 const after=await target.count()?await target.evaluate((el,point)=>({sameHit:el.contains(document.elementFromPoint(point.x,point.y)),rect:el.getBoundingClientRect().toJSON(),label:el.getAttribute("aria-description")}),point):null;
 if(driver==="Space")await p.keyboard.up("Space");else await p.mouse.up();
 await p.clock.runFor(34);
 const clicks=await p.evaluate(()=>communityHeldActionClicks);
 console.log("COMMUNITY_HELD_REVOKE",JSON.stringify({width,driver,mode,point,after,observed,clicks,prompts}));
 const accepted=mode==="stationary"||mode==="sibling";
 if(accepted){
   assert.ok(observed.connected&&observed.active&&after?.sameHit,JSON.stringify({observed,after,point}));
   assert.deepEqual(clicks,[{project:"first",label:"Remove participant",context:label}]);
   assert.deepEqual(prompts,[{type:"confirm",message:"Remove participant — "+label+"?\n\nThis removes participation, posts, credit and outcomes from this project."}]);
 }else{
   assert.deepEqual(clicks,[]);assert.deepEqual(prompts,[]);
   if(mode==="newer")assert.ok(await outside.evaluate(el=>el===document.activeElement));
   else{assert.equal(observed.connected,false);assert.ok(await summary.evaluate(el=>el===document.activeElement));}
 }
 assert.deepEqual(posts,[]);
});
