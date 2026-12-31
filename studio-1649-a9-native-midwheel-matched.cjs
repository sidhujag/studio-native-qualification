for(const width of [320,1180])for(const repeat of [1,2,3])test("Knowledge author midwheel retirement trace "+width+" "+repeat,async t=>{
 const {p,row,item,handlers,posts,terms}=await libraryDesk(t,width,false,{wheel:true});
 Object.assign(item,{version:"1",author:"eng",byline:"Sam",citation:"",body:Array.from({length:120},(_,i)=>"Note "+i).join("\n")});
 delete item.task_key;
 await p.setViewportSize({width,height:420});
 await p.locator("#top-knowledge").press("Enter");await row.waitFor();await row.locator(".kb-card").press("Enter");
 const detail=p.locator("#knowledge-detail"),action=detail.getByRole("button",{name:"Message Sam",exact:true});
 await action.waitFor();await detail.evaluate(el=>el.focus({preventScroll:true}));
 const measure=()=>detail.evaluate(el=>({top:el.querySelector(":scope>.kb-text").getBoundingClientRect().top-el.getBoundingClientRect().top,
   y:el.scrollTop,focus:document.activeElement===el}));
 const before=await measure(),count=terms.filter(q=>q.item).length;
 const snap=handlers.snapshot();handlers.snapshot=()=>snap;
 await detail.evaluate(el=>{
   window.authorWheelTrace=[];
   const trace=(type,more={})=>{const body=el.querySelector(":scope>.kb-text"),action=el.querySelector(".kb-actions");if(!body||!action)return;
     authorWheelTrace.push({type,y:el.scrollTop,body:body.getBoundingClientRect().top,actions:action.getBoundingClientRect().height,...more});};
   const native=Object.getOwnPropertyDescriptor(Element.prototype,"scrollTop");
   Object.defineProperty(el,"scrollTop",{configurable:true,get(){return native.get.call(this);},set(value){
     trace("scrollTop before",{value});native.set.call(this,value);trace("scrollTop after",{value});
   }});
   for(const type of ["wheel","scroll","scrollend"])el.addEventListener(type,e=>trace(type,{trusted:e.isTrusted}),{passive:true});
   new MutationObserver(()=>trace("action mutation")).observe(el.querySelector(".kb-actions"),{subtree:true,attributes:true,attributeFilter:["hidden"]});
   el.addEventListener("wheel",e=>{if(e.isTrusted)window.readerWheel=e.deltaY;},{passive:true});
   el.addEventListener("scrollend",()=>{if(window.readerWheel)window.readerSettled=true;});
 });
 const pane=await detail.boundingBox();await p.mouse.move(pane.x+pane.width/2,pane.y+pane.height/2);await p.mouse.wheel(0,500);
 await p.waitForFunction(()=>document.querySelector("#knowledge-detail").scrollTop>=400);
 const rosterAt=await measure();
 snap.members=snap.members.filter(m=>m.id!=="eng");
 const response=p.waitForResponse(r=>new URL(r.url()).searchParams.get("op")==="snapshot");
 await p.clock.fastForward(16000);await(await response).finished();await p.clock.fastForward(100);
 await action.waitFor({state:"hidden"});await p.waitForFunction(()=>window.readerSettled);
 const after=await measure(),trace=await p.evaluate(()=>authorWheelTrace);
 console.log("KN_AUTHOR_MIDWHEEL",JSON.stringify({width,repeat,before,rosterAt,after,trace}));
 assert.equal(await p.evaluate(()=>window.readerWheel),500);
 assert.ok(after.focus&&after.y<before.y+500&&Math.abs(after.top-before.top+500)<1,JSON.stringify({before,after}));
 assert.equal(terms.filter(q=>q.item).length,count);assert.deepEqual(posts,[]);
});

