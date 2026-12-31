
// Mounted workspace header: real current snapshot counts, actual UI direction.
for(const width of [320,560,1180])for(const dir of ["ltr","rtl"])
test("Workspace mounted stat accent "+width+" "+dir,async t=>{
 const {p,ready,posts}=await boardDesk(t,width);
 await p.setViewportSize({width,height:700});await ready();
 // Desktop Team shows its welcome surface instead of the shared intro.
 if(width===1180)await p.click('[data-view="activity"]');
 const stats=p.locator(".stats");await stats.waitFor();
 await p.waitForFunction(()=>/^\d+$/.test(document.querySelector("#members").textContent.trim())&&/^\d+$/.test(document.querySelector("#working").textContent.trim()));
 const startup=structuredClone(posts);
 assert.deepEqual(startup,[{op:"apps",body:{action:"catalog"}}]);
 const current=await stats.locator("span,strong").allTextContents();
 assert.equal(current[0],"Members");assert.equal(current[2],"Working now");
 await p.evaluate(dir=>document.documentElement.dir=dir,dir);
 const state=await stats.evaluate((el,dir)=>{
   const groups=[...el.children].map(e=>{
     const s=getComputedStyle(e),b=e.getBoundingClientRect(),rows=[...e.children].map(x=>{
       const r=x.getBoundingClientRect(),range=new Range();range.selectNodeContents(x);
       const glyphs=[...range.getClientRects()].filter(q=>q.width>0&&q.height>0);
       return {text:x.textContent,glyphs:glyphs.length,contained:glyphs.every(q=>q.left>=r.left-.6&&q.right<=r.right+.6&&q.left>=-.6&&q.right<=innerWidth+.6),inset:dir==="ltr"?r.left-b.left:b.right-r.right};
     });
     return {left:s.borderLeftWidth,right:s.borderRightWidth,padLeft:parseFloat(s.paddingLeft),padRight:parseFloat(s.paddingRight),rows};
   });
   return {groups,doc:document.documentElement.scrollWidth,viewport:innerWidth};
 },dir);
 console.log("WORKSPACE_MOUNTED_STAT",JSON.stringify({width,dir,current,state}));
 assert.deepEqual(state.groups.flatMap(g=>g.rows.map(r=>r.text)),current);
 assert.ok(state.doc<=state.viewport+1);
 for(const g of state.groups){
   const pad=dir==="ltr"?g.padLeft:g.padRight;
   assert.deepEqual([g.left,g.right],dir==="ltr"?["1px","0px"]:["0px","1px"]);
   assert.ok(pad>=8&&(dir==="ltr"?g.padRight:g.padLeft)===0);
   assert.ok(g.rows.every(r=>r.glyphs&&r.contained&&r.inset>=pad+.4),JSON.stringify(g));
 }
 assert.deepEqual(posts,startup);
});
