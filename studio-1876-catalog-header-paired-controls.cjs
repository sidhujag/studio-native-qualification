
for(const width of [360,1180])for(const mode of ["sibling","changed","newer focus","newer header selection"])
test("Catalog ordinary native no row selection control "+width+" "+mode,async t=>{
 const {p,panel,directory,search,state,calls}=await mount(t,width,760,false,true,6000);
 const items=[0,1,2].map(i=>({...state.app,id:"fictional-"+i,name:"Fictional planner "+i,provider:"Local reference",description:"Fictional local description "+i}));
 const entered=Promise.withResolvers(),held=Promise.withResolvers();let wait=false;
 t.after(()=>held.resolve({items,next:null,pins:[],discover:true}));
 state.hook=d=>{if(d.action!=="catalog")return null;if(wait&&d.filter==="all"){entered.resolve();return held.promise;}return {items,next:null,pins:[],discover:true};};
 await directory();const rows=panel.locator(".ap-row"),current=rows.nth(1);
 await rows.nth(2).waitFor();await rows.first().focus();await p.keyboard.press("Tab");
 await p.evaluate(()=>{window.catalogControlClicks=0;document.addEventListener("click",e=>{if(e.target.closest(".ap-row")){catalogControlClicks++;e.preventDefault();e.stopImmediatePropagation();}},true);});
 const rowState=()=>current.evaluate(async e=>{const {elementPlacement}=await import("/ui.js"),a=elementPlacement(e),r=a.rect,s=getSelection();return {
   focus:e===document.activeElement,focusVisible:e.matches(":focus-visible"),full:a.full,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)),
   text:s.toString(),collapsed:s.isCollapsed,clicks:catalogControlClicks,title:e.querySelector("strong").textContent
 };});
 const before=await rowState();
 assert.deepEqual(before,{focus:true,focusVisible:true,full:true,hit:true,text:"",collapsed:true,clicks:0,title:"Fictional planner 1"});
 const count=calls.filter(d=>d.action==="catalog").length;
 const ix=mode==="changed"?1:2;
 items[ix].description="Accepted new fictional description "+ix;
 if(mode.startsWith("newer"))wait=true;
 state.appRevision++;const tick=p.clock.fastForward(16000);
 let bookmark=null;
 const heading=panel.locator(".ap-heading");
 const headerState=()=>heading.evaluate(e=>{const s=getSelection();return {text:s.toString(),owns:e.contains(s.anchorNode)&&e.contains(s.focusNode),a:s.anchorOffset,f:s.focusOffset};});
 if(wait){
   await entered.promise;
   assert.ok(await heading.evaluate(e=>e===document.activeElement));
   if(mode==="newer focus"){
     for(let i=0;i<12&&!await search.evaluate(e=>e===document.activeElement);i++)await p.keyboard.press("Tab");
     assert.ok(await search.evaluate(e=>e===document.activeElement&&e.matches(":focus-visible")));
   }else{
     const range=await heading.evaluate(e=>{
       const n=e.firstChild,q=new Range();q.setStart(n,0);q.setEnd(n,4);const r=q.getBoundingClientRect();
       window.catalogHeaderPointer=[];for(const type of ["pointerdown","pointerup"])document.addEventListener(type,ev=>catalogHeaderPointer.push({type,trusted:ev.isTrusted,pointer:ev.pointerType}),true);
       return {left:r.left+.1,right:r.right-.1,y:r.y+r.height/2};
     });
     await p.mouse.move(range.left,range.y);await p.mouse.down();await p.mouse.move(range.right,range.y,{steps:10});await p.mouse.up();
     bookmark=await headerState();
     assert.ok(bookmark.owns&&bookmark.text.length>0,JSON.stringify(bookmark));
     assert.deepEqual(await p.evaluate(()=>catalogHeaderPointer),[{type:"pointerdown",trusted:true,pointer:"mouse"},{type:"pointerup",trusted:true,pointer:"mouse"}]);
     await heading.evaluate(e=>{
       window.catalogHeadingNode=e;window.catalogHeadingText=e.firstChild;window.catalogHeadingTrace=[];
       const snapshot=type=>{const s=getSelection(),a=document.activeElement;catalogHeadingTrace.push({type,active:a?.className||"",activeTitle:a?.querySelector("strong")?.textContent||"",text:s.toString(),owns:e.contains(s.anchorNode)&&e.contains(s.focusNode),connected:e.isConnected});};
       document.addEventListener("focusin",()=>snapshot("focusin"),true);
       document.addEventListener("selectionchange",()=>snapshot("selectionchange"));
       new MutationObserver(()=>snapshot("header mutation")).observe(e.parentElement,{childList:true,subtree:true,characterData:true});
       snapshot("before");
     });
   }
   wait=false;held.resolve({items,next:null,pins:[],discover:true});
 }
 await tick;await rows.nth(ix).getByText(items[ix].description,{exact:true}).waitFor();
 let after;
 if(mode==="newer focus"){
   after=await search.evaluate(e=>({focus:e===document.activeElement,focusVisible:e.matches(":focus-visible"),text:getSelection().toString(),collapsed:getSelection().isCollapsed,clicks:catalogControlClicks}));
   assert.deepEqual(after,{focus:true,focusVisible:true,text:"",collapsed:true,clicks:0});
 }else if(mode==="newer header selection"){
   after=await headerState();
   const trace=await heading.evaluate(e=>({sameHeading:e===catalogHeadingNode,sameText:e.firstChild===catalogHeadingText,active:document.activeElement?.className||"",activeTitle:document.activeElement?.querySelector("strong")?.textContent||"",trace:catalogHeadingTrace}));
   console.log("CATALOG_HEADER_NATIVE_TRACE",JSON.stringify({width,bookmark,after,...trace}));
   assert.deepEqual(after,bookmark);
   assert.equal(await p.evaluate(()=>catalogControlClicks),0);
 }else{
   after=await rowState();assert.deepEqual(after,before);
 }
 assert.ok(calls.every(d=>d.action==="catalog"));
 assert.equal(calls.filter(d=>d.action==="catalog").length,count+2);
 console.log("CATALOG_ORDINARY_NATIVE_CONTROL",JSON.stringify({width,mode,before,bookmark,after,calls}));
});
