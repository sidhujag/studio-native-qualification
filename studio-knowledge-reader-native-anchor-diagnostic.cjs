
async function knowledgeResizeDiagnostic(t){
 const {p,open,handlers,user,posts}=await portal(t,{width:1180});await p.setViewportSize({width:1180,height:700});
 Object.assign(user,{conversations:true,briefing:true});handlers.inbox=()=>({unread:0,latest:[]});handlers.briefing=()=>({items:[],threads:[],retired:[]});
 const rows=Array.from({length:8},(_,i)=>({key:"starter:"+String(i+1).repeat(24),kind:"guide",title:"Synthetic guide "+(i+1),byline:"Starter library",timestamp:now-120,summary:"Reference context",scope:"Public guide",status:"reference",version:"2026-12",body:Array.from({length:100},(_,n)=>"Public line "+String(n).padStart(2,"0")+".").join("\n"),checks:0,uses:0,evidence:[]}));
 const calls=[];handlers.knowledge=(_a,_b,_c,q)=>{const id=q.get("item");calls.push(id||"list");return id?{item:rows.find(r=>r.key===id)}:{items:rows,before:"",total:rows.length,disputed:0};};
 await open("/#activity");await p.locator("#open-knowledge").press("Enter");
 const box=p.locator("#knowledge"),current=box.locator('[data-item="'+rows[0].key+'"]'),detail=box.locator("#knowledge-detail");
 await current.waitFor();await current.press("Enter");await detail.locator("h3").getByText(rows[0].title,{exact:true}).waitFor();
 return {p,box,current,detail,posts,calls,rows};
}
for(const width of [320,568])for(const scale of [1,2])for(const anchor of ["native","disabled"])
test("Knowledge repeated reader reflow diagnostic "+width+" "+scale+" "+anchor,async t=>{
 const {p,box,current,detail,posts,calls,rows}=await knowledgeResizeDiagnostic(t);
 if(scale===2)await box.evaluate(el=>{const nodes=[el,...el.querySelectorAll("*")],sizes=nodes.map(n=>parseFloat(getComputedStyle(n).fontSize));nodes.forEach((n,i)=>n.style.setProperty("font-size",sizes[i]*2+"px","important"));});
 if(anchor==="disabled")await detail.evaluate(el=>el.style.setProperty("overflow-anchor","none","important"));
 await box.locator("#knowledge-search").focus();
 for(let i=0;i<70&&!await current.evaluate(el=>el===document.activeElement);i++)await p.keyboard.press("Tab");
 assert.ok(await current.evaluate(el=>el===document.activeElement&&el.matches(":focus-visible")));
 const start=await detail.evaluate(el=>el.scrollTop),pane=await detail.boundingBox();
 await p.mouse.move(pane.x+pane.width/2,pane.y+pane.height/2);await p.mouse.wheel(0,450);
 await p.waitForFunction(y=>document.getElementById("knowledge-detail").scrollTop>=y-1,start+450);await p.waitForTimeout(100);
 const read=mark=>detail.evaluate((el,mark)=>{
   const pane=el.getBoundingClientRect(),text=el.querySelector(".kb-text").firstChild,range=new Range(),lines=text.data.split("\n"),length=lines[0].length+1;
   const line=n=>{range.setStart(text,n*length);range.setEnd(text,n*length+lines[n].length);return range.getBoundingClientRect();};
   const visible=[];for(let i=0;i<lines.length;i++){const r=line(i);if(r.top>=pane.top&&r.bottom<=pane.bottom)visible.push(i);}
   if(mark===null)mark=visible[Math.floor(visible.length/2)];
   const r=line(mark);return {mark,y:el.scrollTop,top:r.top-pane.top,visible:r.top>=pane.top&&r.bottom<=pane.bottom,allVisible:visible,focus:document.activeElement.id||document.activeElement.dataset.item||document.activeElement.tagName,anchor:getComputedStyle(el).overflowAnchor||null,supported:CSS.supports("overflow-anchor:none")};
 },mark);
 const before=await read(null),cycles=[];assert.ok(before.visible&&before.y>=400);
 for(let n=0;n<3;n++){
   await p.setViewportSize({width,height:340});await p.waitForFunction(()=>getComputedStyle(document.querySelector(".kb-browser")).display==="none");await p.waitForTimeout(100);
   const narrowed=await read(before.mark);
   await p.setViewportSize({width:1180,height:700});await current.waitFor();await p.waitForTimeout(100);
   const returned=await read(before.mark);
   cycles.push({n,narrowed,returned});
 }
 console.log("KN_REPEATED_REFLOW",JSON.stringify({width,scale,anchor,before,cycles}));
 assert.ok(cycles.every(c=>c.narrowed.focus==="knowledge-detail"&&c.returned.focus==="knowledge-detail"),JSON.stringify(cycles));
 assert.deepEqual(calls,["list",rows[0].key]);assert.deepEqual(posts,[]);
});
test("Knowledge container quantum diagnostic preserves actual selected reader",async t=>{
 const {p,box,current,detail,posts,calls,rows}=await knowledgeResizeDiagnostic(t);
 const width=async content=>box.evaluate(async(el,content)=>{
   const style=getComputedStyle(el),inset=parseFloat(style.borderLeftWidth)+parseFloat(style.borderRightWidth)+parseFloat(style.paddingLeft)+parseFloat(style.paddingRight);
   el.style.width=(content+inset)+"px";
   const observed=await new Promise(resolve=>{const ro=new ResizeObserver(([entry])=>{ro.disconnect();resolve({contentRect:entry.contentRect.width,box:entry.contentBoxSize[0].inlineSize})});ro.observe(el);});
   const r=el.getBoundingClientRect();
   return {requested:content,rect:r.width-inset,computed:getComputedStyle(el).width,client:el.clientWidth,observed,display:getComputedStyle(el.querySelector(".kb-browser")).display,focus:document.activeElement.id||document.activeElement.dataset.item||document.activeElement.tagName};
 },content);
 const values=[];for(const n of [739,739.75,740,740.25,740.5,740.75,741,742])values.push(await width(n));
 await width(742);await current.focus();
 const narrow=await width(739);assert.equal(narrow.display,"none");await p.waitForFunction(()=>document.activeElement.id==="knowledge-detail");
 const wide=await width(742);assert.equal(wide.display,"flex");assert.ok(await detail.evaluate(e=>document.activeElement===e));
 console.log("KN_CONTAINER_QUANTUM",JSON.stringify({values,narrow,wide}));
 assert.deepEqual(calls,["list",rows[0].key]);assert.deepEqual(posts,[]);
});
