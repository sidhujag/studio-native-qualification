
for(const width of [320,1180])for(const [separator,label] of [["\u2028","line separator"],["\u2029","paragraph separator"]])
test("Unicode Prose separator native direction · "+width+" "+label,async t=>{
 const p=await browser.newPage({viewport:{width,height:760},offline:true,serviceWorkers:"block"});t.after(()=>p.close());
 const requests=[];await p.route("**/*",r=>{requests.push(r.request().url());return r.abort();});
 await p.setContent('<!doctype html><html dir="ltr"><style>'+css+'</style><main class="ap-panel" style="height:760px"><div class="ap-scroll" style="grid-row:3"><div class="ap-content"><div class="ap-result"><article class="ap-article"></article></div></div></div></main></html>');
 const {rasterChange}=require("./support/static_raster.cjs");
 for(const middle of ["שלום 42!","مرحبا 42!"]){
   const lines=["English sample.",middle,"Again!"],text=lines.join(separator),samples=[];
   for(const candidate of [false,true]){
     await p.evaluate(async({text,candidate,helper,nodeSource})=>{
       const make=Function(nodeSource+"\n"+helper+"\nreturn {articleParagraph,node};")(),article=document.querySelector(".ap-article");
       const para=candidate?make.articleParagraph(text):make.node("p","",text);
       if(!candidate)para.style.textAlign="left";
       article.replaceChildren(para);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
     },{text,candidate,helper,nodeSource});
     const para=p.locator(".ap-article > p");
     const g=await para.evaluate((e,lines)=>{
       const n=e.querySelector("span")?.firstChild||e.firstChild,box=e.getBoundingClientRect(),range=(a,b)=>{
         const r=new Range();r.setStart(n,a);r.setEnd(n,b);const q=[...r.getClientRects()].filter(x=>x.width>0&&x.height>0);
         if(q.length!==1)throw Error("Expected one positive glyph rectangle");return q[0].toJSON();
       };
       let offset=0;const rows=lines.map(line=>{
         const a=range(offset,offset+1),b=range(offset+line.length-1,offset+line.length);offset+=line.length+1;
         return {order:Math.sign(b.left+b.right-a.left-a.right),top:a.top-box.top,a,b,
           hit:[a,b].every(q=>e.contains(document.elementFromPoint(q.x+q.width/2,q.y+q.height/2)))};
       });
       const s=getSelection();s.setBaseAndExtent(n,n.length,n,0);const copy=s.toString();s.removeAllRanges();
       return {text:e.textContent,copy,rows};
     },lines);
     assert.equal(g.text,text);assert.ok(g.rows.every(r=>r.hit));
     const shot=()=>p.screenshot({scale:"css",animations:"disabled",caret:"hide"}),shown=await shot();
     await para.evaluate(e=>e.style.visibility="hidden");const hidden=await shot();await para.evaluate(e=>e.style.removeProperty("visibility"));
     const bang=await rasterChange(p,shown,hidden,g.rows[1].b);assert.ok(bang.sameSize&&bang.insideChanged>3&&bang.insideMaxRGB>24);
     samples.push({candidate,g,bang});
   }
   console.log("UNICODE_PROSE_NATIVE_DIRECTION",JSON.stringify({width,label,middle,samples}));
   const [before,after]=samples;
   assert.deepEqual(after.g.rows.map(r=>r.order),before.g.rows.map(r=>r.order),"Authored separator paragraph direction stays exact");
   assert.deepEqual(after.g.rows.slice(1).map((r,i)=>Math.sign(r.top-after.g.rows[i].top)),before.g.rows.slice(1).map((r,i)=>Math.sign(r.top-before.g.rows[i].top)),"Authored separator line progression stays exact");
   assert.equal(after.g.copy,before.g.copy);
 }
 assert.deepEqual(requests,[]);
});
