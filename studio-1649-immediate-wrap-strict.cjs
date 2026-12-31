
for(const mode of ["wheel only","wheel then resize","settled wheel then resize"])
test("Knowledge immediate reader wheel and small height diagnostic "+mode,async t=>{
 const {p,open,handlers,user,posts}=await portal(t,{width:1180,nativeClock:true,wheel:true});await p.setViewportSize({width:1180,height:700});
 Object.assign(user,{conversations:true,briefing:true});handlers.inbox=()=>({unread:0,latest:[]});handlers.briefing=()=>({items:[],threads:[],retired:[]});
 const item={key:"starter:"+"1".repeat(24),kind:"guide",title:"Reference",byline:"Starter library",timestamp:now-120,
   summary:"Reading notes",scope:"Public guide",status:"reference",version:"2026-12",source:"https://example.invalid/reference",
   body:Array.from({length:100},(_,i)=>"Public reading line "+i+".").join("\n"),checks:0,uses:0,evidence:[]};
 handlers.knowledge=(_a,_b,_c,q)=>q.has("item")?{item}:{items:[item],before:"",total:1,disputed:0};
 await open("/#activity");await p.locator("#open-knowledge").press("Enter");await p.locator("#knowledge-list .kb-card").press("Enter");
 const pane=p.locator("#knowledge-detail"),link=pane.locator(".kb-source a");await link.waitFor();await pane.focus();
 for(let i=0;i<5&&!await link.evaluate(a=>a===document.activeElement);i++)await p.keyboard.press("Tab");
 await p.setViewportSize({width:568,height:340});await p.waitForTimeout(100);
 const read=()=>link.evaluate(a=>{const r=a.getBoundingClientRect(),el=a.closest("#knowledge-detail"),b=el.getBoundingClientRect();
   return {active:a===document.activeElement,visible:r.top>=b.top&&r.bottom<=b.bottom,offset:el.scrollTop,max:el.scrollHeight-el.clientHeight,linkTop:r.top-b.top,linkBottom:r.bottom-b.top,height:b.height,page:scrollY};});
 const before=await read();assert.ok(before.active&&before.visible&&before.offset>700,JSON.stringify(before));
 await pane.evaluate(el=>{window.knowledgeMotionTrace=[];const note=e=>window.knowledgeMotionTrace.push({type:e.type,trusted:e.isTrusted,offset:el.scrollTop,max:el.scrollHeight-el.clientHeight,height:innerHeight,time:performance.now()});for(const type of ["wheel","scroll","scrollend"])el.addEventListener(type,note,{passive:true});window.addEventListener("resize",note);});
 const box=await pane.boundingBox();await p.mouse.move(box.x+box.width/2,box.y+box.height/2);await p.mouse.wheel(0,-95);
 if(mode==="settled wheel then resize"){await p.waitForFunction(y=>document.querySelector("#knowledge-detail").scrollTop<=y,before.offset-95);await p.waitForTimeout(100);}
 const atResize=await read();
 if(mode!=="wheel only")await p.setViewportSize({width:568,height:348});
 await p.waitForTimeout(260);const final=await read(),trace=await p.evaluate(()=>knowledgeMotionTrace);
 console.log("KN_IMMEDIATE_WHEEL",JSON.stringify({mode,before,atResize,final,trace}));
 assert.ok(final.active);assert.ok(trace.some(e=>e.type==="wheel"&&e.trusted));assert.equal(final.page,before.page);
 assert.equal(final.offset,Math.min(before.offset-95,final.max),JSON.stringify({mode,before,atResize,final,trace}));
 assert.equal(final.visible,false,JSON.stringify({mode,before,atResize,final,trace}));assert.deepEqual(posts,[]);
});
for(const width of [320,568])test("Knowledge enlarged wrapped body reflow diagnostic "+width,async t=>{
 const {p,open,handlers,user,posts}=await portal(t,{width:1180,wheel:true});await p.setViewportSize({width:1180,height:700});
 Object.assign(user,{conversations:true,briefing:true});handlers.inbox=()=>({unread:0,latest:[]});handlers.briefing=()=>({items:[],threads:[],retired:[]});
 const item={key:"starter:"+"2".repeat(24),kind:"guide",title:"Wrapped reference",byline:"Starter library",timestamp:now-120,
   summary:"Reading notes",scope:"Public guide",status:"reference",version:"2026-12",body:Array.from({length:100},(_,i)=>"Reading "+String(i).padStart(3,"0")+" · a longer wrapped paragraph with references and extended words to ensure native line wrapping.").join("\n"),checks:0,uses:0,evidence:[]};
 handlers.knowledge=(_a,_b,_c,q)=>q.has("item")?{item}:{items:[item],before:"",total:1,disputed:0};
 await open("/#activity");await p.locator("#open-knowledge").press("Enter");await p.locator("#knowledge-list .kb-card").press("Enter");
 const box=p.locator("#knowledge"),detail=p.locator("#knowledge-detail");await detail.locator(".kb-text").waitFor();
 await box.evaluate(el=>{const nodes=[el,...el.querySelectorAll("*")],sizes=nodes.map(n=>parseFloat(getComputedStyle(n).fontSize));nodes.forEach((n,i)=>n.style.fontSize=sizes[i]*2+"px");});
 await detail.focus();
 const pane=await detail.boundingBox();await p.mouse.move(pane.x+pane.width/2,pane.y+pane.height/2);await p.mouse.wheel(0,500);await p.waitForFunction(()=>document.querySelector("#knowledge-detail").scrollTop>=500);await p.waitForTimeout(100);
 const read=mark=>detail.evaluate((el,mark)=>{const text=el.querySelector(".kb-text").firstChild,b=el.getBoundingClientRect(),range=new Range(),lines=text.data.split("\n"),step=lines[0].length+1;
   const first=n=>{range.setStart(text,n*step);range.setEnd(text,n*step+11);return range.getBoundingClientRect();};
   if(mark===null)for(let i=0;i<lines.length;i++){const r=first(i);if(r.top>=b.top+10&&r.bottom<=b.bottom-10){mark=i;break;}}
   const r=first(mark);return {mark,offset:el.scrollTop,max:el.scrollHeight-el.clientHeight,visible:r.top>=b.top&&r.bottom<=b.bottom,top:r.top-b.top,focus:document.activeElement.id};},mark);
 const before=await read(null);assert.ok(before.visible&&before.offset>=500&&before.focus==="knowledge-detail");
 const cycles=[];for(let n=0;n<3;n++){await p.setViewportSize({width,height:340});await p.waitForTimeout(100);const narrow=await read(before.mark);await p.setViewportSize({width:1180,height:700});await p.waitForTimeout(100);const wide=await read(before.mark);cycles.push({n,narrow,wide});}
 console.log("KN_WRAPPED_REFLOW",JSON.stringify({width,before,cycles}));
 for(const {n,narrow,wide} of cycles){
   assert.equal(narrow.focus,before.focus);assert.equal(narrow.offset,Math.min(before.offset,narrow.max),JSON.stringify({n,before,narrow}));
   assert.deepEqual(wide,before,JSON.stringify({n,before,wide}));
 }assert.deepEqual(posts,[]);
});
