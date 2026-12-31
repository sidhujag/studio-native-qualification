
for(const width of [320,1180])for(const mode of ["create","add","remove"])test("Channel member Find · Enter is search, not membership mutation "+mode+" at "+width,async t=>{
 const {p,open,handlers,user,posts}=await portal(t,{width});
 user.briefing=true;
 const group={id:4,title:"Release review",revision:1,members:mode==="add"?["coordinator"]:["eng","dev-1"]};
 handlers.briefing=()=>({threads:[{thread:"group:4",title:group.title,preview:"Planning",created_at:now}],items:[],retired:[]});
 handlers.conversation=thread=>({thread,group,items:[]});
 handlers.group=()=>({status:400,error:"Synthetic group receipt"});
 await open("/#activity");
 if(mode==="create"){
   await enterNewChannel(p);await p.fill("#group-name",group.title);
 }else{
   await enterHistory(p);await p.locator("#conversations [role=button]").first().click();await p.click("#manage-group");
   if(mode==="remove")await p.click("#group-remove");
 }
 const search=p.locator("#group-find"),save=p.locator("#group-save"),sam=p.getByRole("checkbox",{name:"Sam",exact:true});
 await search.fill("Sam");await sam.check();assert.equal(await p.textContent("#group-total"),"1 person");assert.ok(await save.isEnabled());
 await p.evaluate(()=>{
   window.groupFindEnterEvents=[];
   const form=document.getElementById("group-form");
   form.addEventListener("keydown",e=>{if(e.key==="Enter")window.groupFindEnterEvents.push({event:"keydown",id:e.target.id,trusted:e.isTrusted});},true);
   form.addEventListener("submit",e=>window.groupFindEnterEvents.push({event:"submit",id:e.submitter?.id,trusted:e.isTrusted}),true);
 });
 await search.focus();await p.keyboard.press("Enter");
 const first=await p.evaluate(()=>window.groupFindEnterEvents.slice());
 const entered=first.filter(e=>e.event==="submit");
 if(entered.length)await p.waitForSelector("#group-notice:has-text('Synthetic group receipt')");
 console.log("GROUP_FIND_NATIVE_ENTER",JSON.stringify({width,mode,first,posts:posts.map(x=>({op:x.op,body:x.body})),focus:await p.evaluate(()=>document.activeElement.id)}));
 assert.deepEqual(first[0],{event:"keydown",id:"group-find",trusted:true});
 assert.equal(entered.length,0,JSON.stringify(first));
 assert.equal(posts.length,0);
 assert.equal(await search.inputValue(),"Sam");assert.ok(await sam.isChecked());
 assert.ok(await search.evaluate(e=>e===document.activeElement));
 // Held native Enter remains local to Find. Synthetic IME key events
 // verify only the event guard, not actual platform composition behavior.
 await p.keyboard.down("Enter");await p.keyboard.down("Enter");await p.keyboard.up("Enter");
 assert.equal(await p.evaluate(()=>window.groupFindEnterEvents.filter(e=>e.event==="submit").length),0);
 const composition=await search.evaluate(el=>{
   const composing=new KeyboardEvent("keydown",{key:"Enter",isComposing:true,bubbles:true,cancelable:true});
   const ime=new KeyboardEvent("keydown",{key:"Enter",bubbles:true,cancelable:true});
   Object.defineProperty(ime,"keyCode",{value:229});
   return [el.dispatchEvent(composing),el.dispatchEvent(ime)];
 });
 assert.deepEqual(composition,[true,true]);assert.deepEqual(posts,[]);
 await save.focus();await p.keyboard.press("Enter");
 await p.waitForSelector("#group-notice:has-text('Synthetic group receipt')");
 await p.waitForFunction(()=>window.groupFindEnterEvents.filter(e=>e.event==="submit").length===1);
 const final=await p.evaluate(()=>window.groupFindEnterEvents.slice());
 assert.deepEqual(final.slice(-2),[{event:"keydown",id:"group-save",trusted:true},{event:"submit",id:"group-save",trusted:true}]);
 assert.equal(posts.length,1);
 for(const post of posts){
   assert.equal(post.body.action,mode+"_group");assert.deepEqual(post.body.members,["eng"]);assert.deepEqual(post.body.teams,[]);
   if(mode==="create")assert.equal(post.body.title,group.title);
   else{assert.equal(post.body.group_id,group.id);assert.equal(post.body.revision,group.revision);}
 }
});
for(const width of [320,1180])test("Channel member Find · name field retains intentional create Enter at "+width,async t=>{
 const {p,open,handlers,user,posts}=await portal(t,{width});user.briefing=true;
 handlers.briefing=()=>({threads:[],items:[],retired:[]});handlers.group=()=>({status:400,error:"Synthetic group receipt"});
 await open("/#activity");await enterNewChannel(p);
 const name=p.locator("#group-name");await name.fill("Release review");
 assert.ok(await p.locator("#group-save").isEnabled());
 await name.press("Enter");await p.waitForSelector("#group-notice:has-text('Synthetic group receipt')");
 assert.equal(posts.length,1);assert.equal(posts[0].body.action,"create_group");assert.equal(posts[0].body.title,"Release review");
});
