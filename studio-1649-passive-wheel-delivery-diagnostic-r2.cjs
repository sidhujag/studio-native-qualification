
for(const width of [1180])for(const settled of [false,true])for(const repeat of [1,2,3])for(const mode of ["collision"])
test("Knowledge passive author native wheel delivery "+width+" "+mode+" "+(settled?"full delivery":"early sample")+" "+repeat,async t=>{
 const {p,row,item,handlers,posts,reads,terms}=await libraryDesk(t,width,false,{wheel:true});
 Object.assign(item,{version:"1",author:"eng",byline:"Sam",body:Array.from({length:120},(_,i)=>"Public reading line "+String(i).padStart(3,"0")+".").join("\n")});
 await p.setViewportSize({width,height:420});
 await p.locator("#top-knowledge").press("Enter");await row.waitFor();await row.locator(".kb-card").press("Enter");
 const detail=p.locator("#knowledge-detail"),action=detail.getByRole("button",{name:"Message Sam",exact:true});
 await action.waitFor();
 // Calibrate a genuine line wrap with the same native control metrics.
 const cap=await action.evaluate(el=>{
   el.style.setProperty("font-size","32px","important");el.style.whiteSpace="normal";
   const probe=el.cloneNode(true);Object.assign(probe.style,{position:"absolute",visibility:"hidden",pointerEvents:"none",width:"max-content",maxWidth:"none",minWidth:"0",maxInlineSize:"none",whiteSpace:"nowrap"});el.after(probe);
   const plain=probe.getBoundingClientRect().width;probe.textContent="Message Sam · eng";const marked=probe.getBoundingClientRect().width;probe.remove();
   const width=Math.floor((plain+marked)/2);el.style.maxInlineSize=width+"px";return {plain,marked,width};
 });
 assert.ok(cap.plain<cap.width&&cap.width<cap.marked,JSON.stringify(cap));
 await detail.evaluate(el=>el.focus({preventScroll:true}));
 const count=terms.filter(q=>q.item).length,chatReads=reads.filter(op=>op==="messages").length;
 await detail.evaluate(el=>{
   window.knowledgePassiveTrace=[];
   const record=(type,more={})=>{const body=el.querySelector(":scope>.kb-text"),actions=el.querySelector(".kb-actions");
     if(!body||!actions)return; // This diagnostic owns only the mounted article, not teardown.
     knowledgePassiveTrace.push({type,y:el.scrollTop,body:body.getBoundingClientRect().top,actions:actions.getBoundingClientRect().height,...more});};
   const native=Object.getOwnPropertyDescriptor(Element.prototype,"scrollTop");
   Object.defineProperty(el,"scrollTop",{configurable:true,get(){return native.get.call(this);},set(value){
     record("author scrollTop write before",{value});native.set.call(this,value);record("author scrollTop write after",{value});
   }});
   for(const type of ["wheel","scroll","scrollend"])el.addEventListener(type,e=>record(type,{trusted:e.isTrusted}),{passive:true});
 });
 const pane=await detail.boundingBox();await p.mouse.move(pane.x+pane.width/2,pane.y+pane.height/2);await p.mouse.wheel(0,500);
 await p.waitForFunction(()=>document.querySelector("#knowledge-detail").scrollTop>=400);await p.waitForTimeout(100);
 const early=await detail.evaluate(el=>({y:el.scrollTop,trace:knowledgePassiveTrace.slice()}));
 if(settled)await p.waitForFunction(()=>document.querySelector("#knowledge-detail").scrollTop===500);
 console.log("KN_PASSIVE_EARLY",JSON.stringify({settled,repeat,early}));
 const measure=mark=>detail.evaluate((el,mark)=>{
   const pane=el.getBoundingClientRect(),actions=el.querySelector(".kb-actions"),body=el.querySelector(":scope>.kb-text"),txt=body.firstChild,range=new Range(),lines=txt.data.split("\n"),step=lines[0].length+1;
   const rect=n=>{range.setStart(txt,n*step);range.setEnd(txt,n*step+lines[n].length);return range.getBoundingClientRect();};
   if(mark===null)for(let i=0;i<lines.length;i++){const r=rect(i);if(r.top>=pane.top+30&&r.bottom<=pane.bottom-30){mark=i;break;}}
   const r=rect(mark),a=actions.getBoundingClientRect(),b=body.getBoundingClientRect();
   return {mark,offset:r.top-pane.top,visible:r.top>=pane.top&&r.bottom<=pane.bottom,y:el.scrollTop,actionsAbove:a.bottom<=pane.top,actionsHeight:a.height,bodyTop:b.top-pane.top,focus:document.activeElement.id};
 },mark);
 const before=await measure(null);assert.ok(before.visible&&before.actionsAbove&&before.focus==="knowledge-detail",JSON.stringify(before));
 const snap=handlers.snapshot();handlers.snapshot=()=>snap;
 if(mode==="collision"){const other=snap.members.find(m=>m.id==="dev-1");other.name="Sam";other.role="Lead";}
 else snap.members=snap.members.filter(m=>m.id!=="eng");
 const response=p.waitForResponse(r=>new URL(r.url()).searchParams.get("op")==="snapshot");await p.clock.fastForward(16000);await(await response).finished();await p.clock.fastForward(100);
 if(mode==="collision")await detail.getByRole("button",{name:"Message Sam · eng",exact:true}).waitFor();else await action.waitFor({state:"hidden"});
 const after=await measure(before.mark);
 const trace=await p.evaluate(()=>knowledgePassiveTrace);
 console.log("KN_PASSIVE_DELIVERY",JSON.stringify({width,mode,settled,repeat,cap,before,after,trace}));
 assert.notEqual(after.actionsHeight,before.actionsHeight,"real action geometry changes");
 assert.ok(after.visible&&after.focus===before.focus&&Math.abs(after.offset-before.offset)<1,JSON.stringify({before,after}));
 assert.equal(terms.filter(q=>q.item).length,count);assert.equal(reads.filter(op=>op==="messages").length,chatReads+1);assert.deepEqual(posts,[]);
});
