
for(const width of [320,1180])test("History native selection engine witness · "+width,async t=>{
 const {p,threads,posts,reads}=await passiveCurrentBriefing(t,width);
 await p.setViewportSize({width,height:480});
 const text="Fictional current preview words";
 threads[0].preview=text;await passiveBriefingTick(p);await enterHistory(p);
 const row=p.locator('#conversations [data-thread="dm:eng"]'),preview=row.locator(".copy small");await preview.waitFor();
 assert.equal(await preview.textContent(),text);await preview.scrollIntoViewIfNeeded();
 await p.evaluate(()=>{window.historyWitness=[];for(const type of ["pointerdown","pointerup","pointermove","mousedown","mouseup","selectionchange"])document.addEventListener(type,e=>historyWitness.push({type,trusted:e.isTrusted,buttons:e.buttons??null,tag:e.target?.tagName??null}),{capture:true});});
 async function attempt(loc,label){
   const handle=await loc.elementHandle();
   const glyphs=await handle.evaluate(e=>{const n=e.firstChild,r=new Range(),rect=i=>{r.setStart(n,i);r.setEnd(n,i+1);const b=r.getBoundingClientRect();return {x:b.left,y:b.top+b.height/2,right:b.right,hit:e.contains(document.elementFromPoint(b.left+b.width/2,b.top+b.height/2))};};
     const chain=[];for(let x=e;x&&chain.length<5;x=x.parentElement){const s=getComputedStyle(x);chain.push({tag:x.tagName,cls:x.className,userSelect:s.userSelect??null,webkitUserSelect:s.webkitUserSelect??null,property:s.getPropertyValue("-webkit-user-select"),selectProperty:s.getPropertyValue("user-select")});}
     return {first:rect(0),last:rect(8),chain};});
   assert.ok(glyphs.first.hit&&glyphs.last.hit&&Math.abs(glyphs.first.y-glyphs.last.y)<1,JSON.stringify({label,glyphs}));
   const select=()=>handle.evaluate(el=>{const s=getSelection();return {text:s.toString(),owns:el.contains(s.anchorNode)&&el.contains(s.focusNode),range:s.rangeCount,connected:el.isConnected,open:document.getElementById("chat-history").open};});
   await p.evaluate(()=>historyWitness.length=0);
   await p.mouse.move(glyphs.first.x+.5,glyphs.first.y);await p.mouse.down();
   try{await p.mouse.move(glyphs.last.right-.5,glyphs.last.y,{steps:10});
     const held=await select();await p.mouse.up();const released=await select();
     const pointer=await p.evaluate(()=>historyWitness.slice());
     console.log("HISTORY_SELECTION_WITNESS",JSON.stringify({width,label,glyphs,held,released,pointer}));
     assert.ok(pointer.some(e=>e.type==="pointerdown"&&e.trusted&&e.buttons===1)&&pointer.some(e=>e.type==="pointermove"&&e.trusted&&e.buttons===1)&&pointer.some(e=>e.type==="pointerup"&&e.trusted));
     return {held,released};
   }finally{await p.mouse.up().catch(()=>{});}
 }
 await attempt(preview,"actual History button preview");
 if(!await p.locator("#chat-history").evaluate(e=>e.open)){
   if(await p.isVisible("#detail[open]")){await p.click("#close");await p.waitForSelector("#detail[open]",{state:"hidden"});}
   await enterHistory(p);
 }
 // Detached neutral input controls, only after recording the untouched actual
 // product button. They diagnose native drag/selection transport, never set
 // Selection ranges and never change the actual History row or CSS.
 let neutralText;
 for(const kind of ["text","button","button selectable"]){
   const neutral=await p.evaluateHandle(({kind,text})=>{
     const dialog=document.getElementById("chat-history"),r=dialog.getBoundingClientRect();
     const e=document.createElement(kind==="text"?"div":"button");if(e.tagName==="BUTTON")e.type="button";
     e.id="history-neutral-witness";e.style.position="fixed";e.style.left=Math.max(12,r.left+16)+"px";e.style.top=Math.max(12,r.top+16)+"px";e.style.zIndex="100";e.style.background="#eee";e.style.color="#111";e.style.padding="4px 8px";e.style.fontSize="16px";
     if(kind==="button selectable"){e.style.setProperty("-webkit-user-select","text");e.style.setProperty("user-select","text");}
     e.textContent=text;dialog.append(e);return e;
   },{kind,text});
   try{const result=await attempt(p.locator("#history-neutral-witness"),"neutral "+kind);
     if(kind==="text")neutralText=result;
   }finally{await neutral.evaluate(e=>e.remove());}
 }
 assert.ok(neutralText.held.owns&&neutralText.held.text.includes("Fictional")&&neutralText.held.range===1||neutralText.released.owns&&neutralText.released.text.includes("Fictional")&&neutralText.released.range===1,JSON.stringify(neutralText));
 assert.deepEqual(posts,[]);
});
