
for(const mode of ["wheel only","wheel then resize","settled wheel then resize"])
test("Knowledge observed layout delivery then native wheel "+mode,async t=>{
 const {p,open,handlers,user,posts}=await portal(t,{width:1180,nativeClock:true,wheel:true});await p.setViewportSize({width:1180,height:700});
 Object.assign(user,{conversations:true,briefing:true});handlers.inbox=()=>({unread:0,latest:[]});handlers.briefing=()=>({items:[],threads:[],retired:[]});
 const item={key:"starter:"+"1".repeat(24),kind:"guide",title:"Reference",byline:"Starter library",timestamp:now-120,
   summary:"Reading notes",scope:"Public guide",status:"reference",version:"2026-12",source:"https://example.invalid/reference",
   body:Array.from({length:100},(_,i)=>"Public reading line "+i+".").join("\n"),checks:0,uses:0,evidence:[]};
 handlers.knowledge=(_a,_b,_c,q)=>q.has("item")?{item}:{items:[item],before:"",total:1,disputed:0};
 await open("/#activity");await p.locator("#open-knowledge").press("Enter");await p.locator("#knowledge-list .kb-card").press("Enter");
 const pane=p.locator("#knowledge-detail"),link=pane.locator(".kb-source a");await link.waitFor();await pane.focus();
 for(let i=0;i<5&&!await link.evaluate(a=>a===document.activeElement);i++)await p.keyboard.press("Tab");
 await pane.evaluate(el=>{
   window.knowledgeDeliveryTrace=[];
   const note=type=>window.knowledgeDeliveryTrace.push({type,width:innerWidth,height:innerHeight,offset:el.scrollTop,max:el.scrollHeight-el.clientHeight,paneWidth:el.clientWidth,paneHeight:el.clientHeight,time:performance.now()});
   window.addEventListener("resize",()=>note("window resize"));
   const observer=new ResizeObserver(()=>note("pane resize"));observer.observe(el);
 });
 await p.setViewportSize({width:568,height:340});await p.waitForTimeout(100);
 const read=()=>link.evaluate(a=>{const r=a.getBoundingClientRect(),el=a.closest("#knowledge-detail"),b=el.getBoundingClientRect();
   return {active:a===document.activeElement,visible:r.top>=b.top&&r.bottom<=b.bottom,offset:el.scrollTop,max:el.scrollHeight-el.clientHeight,linkTop:r.top-b.top,linkBottom:r.bottom-b.top,height:b.height,page:scrollY};});
 const early=await read(),earlySignals=await p.evaluate(()=>knowledgeDeliveryTrace.slice());
 console.log("KN_EARLY_LAYOUT",JSON.stringify({mode,early,earlySignals}));
 // Keep the original early sample separately. Require actual new pane delivery,
 // not visibility itself, before repeating the existing input precondition.
 await p.waitForFunction(()=>knowledgeDeliveryTrace.some(e=>e.type==="pane resize"&&e.width===568&&e.height===340));
 const before=await read(),delivered=await p.evaluate(()=>knowledgeDeliveryTrace.slice());
 console.log("KN_DELIVERED_LAYOUT",JSON.stringify({mode,before,delivered}));
 assert.ok(before.active&&before.visible&&before.offset>700,JSON.stringify(before));
 await pane.evaluate(el=>{window.knowledgeMotionTrace=[];const note=e=>window.knowledgeMotionTrace.push({type:e.type,trusted:e.isTrusted,offset:el.scrollTop,max:el.scrollHeight-el.clientHeight,height:innerHeight,time:performance.now()});for(const type of ["wheel","scroll","scrollend"])el.addEventListener(type,note,{passive:true});window.addEventListener("resize",note);});
 const box=await pane.boundingBox();await p.mouse.move(box.x+box.width/2,box.y+box.height/2);await p.mouse.wheel(0,-95);
 if(mode==="settled wheel then resize"){await p.waitForFunction(y=>document.querySelector("#knowledge-detail").scrollTop<=y,before.offset-95);await p.waitForTimeout(100);}
 const atResize=await read();
 if(mode!=="wheel only")await p.setViewportSize({width:568,height:348});
 await p.waitForTimeout(260);const final=await read(),trace=await p.evaluate(()=>knowledgeMotionTrace);
 console.log("KN_DELIVERED_WHEEL",JSON.stringify({mode,before,atResize,final,trace}));
 assert.ok(final.active);assert.ok(trace.some(e=>e.type==="wheel"&&e.trusted));assert.equal(final.page,before.page);
 assert.equal(final.offset,Math.min(before.offset-95,final.max),JSON.stringify({mode,before,atResize,final,trace}));
 assert.equal(final.visible,false,JSON.stringify({mode,before,atResize,final,trace}));assert.deepEqual(posts,[]);
});