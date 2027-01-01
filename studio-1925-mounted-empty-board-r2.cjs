
// Actual mounted owner board keeps one real task lane; all-empty intentionally renders a summary. No record
// mutation, task activation, or provider action. The live renderer supplies
// real lane headings, icons, counters and exact current captions.
for(const [width,height,scale] of [[240,480,3],[280,640,3],[320,640,1],[819,640,2]])for(const dir of ["ltr","rtl"])
test("Mounted empty board lane words "+[width,height,scale,dir].join(" "),async t=>{
 const reports=[];
 for(const anchor of ["working","done"]){
 const {p,open,data,posts,members}=await boardDesk(t,width,{nativeClock:true,wheel:true});
 const occupied=data.lanes.find(lane=>lane.id===anchor),card=occupied.items[0];
 assert.ok(card&&card.key);
 for(const lane of data.lanes)Object.assign(lane,{items:[],count:0,before:""});
 Object.assign(occupied,{items:[card],count:1,before:""});
 Object.assign(data.decisions,{items:[],count:0});
 for(const member of members)if(member.assignment?.key!==card.key)delete member.assignment;
 await p.setViewportSize({width,height});await p.evaluate(dir=>document.documentElement.dir=dir,dir);
 await open();await p.locator('#board-lanes [data-lane="'+anchor+'"] .team-card').waitFor();
 await p.waitForFunction(()=>document.querySelectorAll("#board-lanes .empty-lane").length===4);
 await p.evaluate(()=>document.fonts.ready);
 const nodes=p.locator("#board-lanes .empty-lane");
 const labels=await nodes.allTextContents();
 assert.deepEqual([...labels].sort(),["No progress reported","Nothing blocked","Nothing queued","Nothing to review","Nothing completed yet"].filter(label=>label!==(anchor==="working"?"No progress reported":"Nothing completed yet")).sort());
 await p.evaluate(scale=>{
   const all=[...document.querySelectorAll("#board-lanes,#board-lanes *")].filter(e=>e instanceof HTMLElement);
   const sizes=all.map(e=>parseFloat(getComputedStyle(e).fontSize));
   all.forEach((e,i)=>e.style.setProperty("font-size",sizes[i]*scale+"px","important"));
 },scale);
 const rows=await nodes.evaluateAll(els=>els.map(el=>{
   const lane=el.closest(".team-lane"),text=el.firstChild,style=getComputedStyle(el);
   const measure=document.createElement("span");Object.assign(measure.style,{position:"fixed",visibility:"hidden",whiteSpace:"nowrap",fontFamily:style.fontFamily,fontSize:style.fontSize,fontWeight:style.fontWeight,letterSpacing:style.letterSpacing});document.body.append(measure);
   const words=[];for(const m of text.data.matchAll(/\S+/gu)){measure.textContent=m[0];const natural=measure.getBoundingClientRect().width,r=new Range();r.setStart(text,m.index);r.setEnd(text,m.index+m[0].length);const lines=new Set([...r.getClientRects()].filter(g=>g.width&&g.height).map(g=>Math.round(g.top*4)/4)).size;words.push({word:m[0],natural,lines,avoidable:lines>1&&natural<=lane.getBoundingClientRect().width-8});}measure.remove();
   el.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"});
   const glyphs=[];for(const m of text.data.matchAll(/\S/gu)){const q=new Range();q.setStart(text,m.index);q.setEnd(text,m.index+m[0].length);const a=q.getBoundingClientRect(),b=el.getBoundingClientRect();glyphs.push({letter:m[0],full:a.width>0&&a.height>0&&a.left>=b.left-.6&&a.right<=b.right+.6&&a.left>=-.6&&a.right<=innerWidth+.6&&a.top>=-.6&&a.bottom<=innerHeight+.6,hit:el.contains(document.elementFromPoint(a.x+a.width/2,a.y+a.height/2))});}
   const heading=lane.querySelector(".lane-heading"),rect=lane.getBoundingClientRect();return {text:text.data,words,glyphs,rect:rect.toJSON(),icon:!!heading?.querySelector("svg"),heading:heading?.textContent};
 }));
 const report={width,height,scale,dir,anchor,rows,overflow:await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)};
 console.log("MOUNTED_EMPTY_BOARD",JSON.stringify(report));
 reports.push(report);
 assert.ok(posts.every(post=>post.op==="apps"&&post.body.action==="catalog"));
 }
 assert.deepEqual([...new Set(reports.flatMap(report=>report.rows.map(row=>row.text)))].sort(),
   ["No progress reported","Nothing blocked","Nothing queued","Nothing to review","Nothing completed yet"].sort());
 for(const report of reports){
 assert.ok(report.overflow<=1,JSON.stringify(report));
 for(const row of report.rows){assert.ok(row.heading&&row.glyphs.length&&row.glyphs.every(g=>g.full&&g.hit),JSON.stringify(row));assert.ok(!row.words.some(w=>w.avoidable),JSON.stringify(row));}
 }
});
