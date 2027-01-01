
// Qualification-only real mounted owner review of synthetic peer/receipt data.
for(const [width,height,scale,dir] of [[320,240,.65,"ltr"],[320,480,1,"rtl"],[320,240,3,"rtl"],[1180,480,1,"ltr"]])
test("Mounted nested Peer disclosure native target "+[width,height,scale,dir].join(" "),async t=>{
 const {p,posts,queries,reads}=await sharedUsePage(t,{width});
 await p.setViewportSize({width,height});await p.evaluate(dir=>document.documentElement.dir=dir,dir);
 const selector=":is(#peer-records,#uses-records)>.learn-item>summary",rows=p.locator(selector),total=await rows.count();
 assert.equal(total,7,"actual five peer records plus two current public receipts");
 const coarse=await p.evaluate(()=>matchMedia("(any-pointer:coarse)").matches);assert.equal(coarse,width===320);
 await rows.evaluateAll((summaries,scale)=>{const es=summaries.flatMap(e=>[e,...e.querySelectorAll("*")]),sizes=es.map(e=>parseFloat(getComputedStyle(e).fontSize));es.forEach((e,i)=>e.style.fontSize=sizes[i]*scale+"px");},scale);
 const initialReads=reads.length,initialQueries=[...queries],observed=[];
 for(const row of await rows.all()){
   const measure=()=>row.evaluate(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e),x=r.x+r.width/2,y=r.y+r.height/2;
     return {text:e.textContent,width:r.width,height:r.height,min:getComputedStyle(e).minHeight,open:e.parentElement.open,hit:e.contains(document.elementFromPoint(x,y)),overflow:document.documentElement.scrollWidth-innerWidth};
   });
   const land=async block=>{await row.evaluate(async(e,block)=>{e.scrollIntoView({block,inline:"nearest",behavior:"instant"});await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));},block);return row.evaluate((e,block)=>{let r=e.getBoundingClientRect(),x=r.x+r.width/2,y=block==="start"?r.top+2:block==="end"?r.bottom-2:r.y+r.height/2;if(!e.contains(document.elementFromPoint(x,y))){window.scrollBy({top:y-innerHeight/2,behavior:'instant'});r=e.getBoundingClientRect();x=r.x+r.width/2;y=block==='start'?r.top+2:block==='end'?r.bottom-2:r.y+r.height/2;}return {x,y,hit:e.contains(document.elementFromPoint(x,y))};},block);};
   await land("center");const before=await measure();assert.ok(before.text&&before.width>=44&&before.height>0&&before.overflow<=1);assert.equal(before.open,false);
   // Record every actual target before deciding the strict minimum at end.
   // Baseline can complete native disclosure activation even if targets fail 44px.
   const point=await land("end");assert.ok(point.hit,JSON.stringify({before,point}));
   if(coarse)await p.touchscreen.tap(point.x,point.y);else await p.mouse.click(point.x,point.y);
   await row.evaluate(e=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   assert.ok((await measure()).open,"native edge gesture expands exact reading disclosure");
   const back=await land("start");assert.ok(back.hit,JSON.stringify({before,back}));
   if(coarse)await p.touchscreen.tap(back.x,back.y);else await p.mouse.click(back.x,back.y);
   await row.evaluate(e=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   const after=await measure();assert.equal(after.open,false);assert.equal(after.text,before.text);assert.equal(after.width,before.width);assert.equal(after.height,before.height);
   observed.push({before,after,point,back});
 }
 console.log("NESTED_PEER_NATIVE",JSON.stringify({width,height,scale,dir,coarse,observed}));
 assert.equal(reads.length,initialReads);assert.deepEqual(queries,initialQueries);assert.deepEqual(posts,[]);
 if(coarse)assert.ok(observed.every(({before})=>before.height>=44&&parseFloat(before.min)>=44),'all actual coarse nested reading disclosures at least44px: '+JSON.stringify(observed.map(({before})=>({text:before.text,height:before.height,min:before.min}))));
});
