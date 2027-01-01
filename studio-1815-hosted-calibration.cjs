
for(const width of [320,1180])test("Find calibration exact hosted line geometry "+width,async t=>{
 const {p,panel,directory,find,state}=await mount(t,width,760),sample=state.rows.find(r=>r.kind==="method");
 const refs=[0,1].map(i=>({...sample,id:"method:"+(121+i),reference:"method:"+(121+i),title:"Same reference",description:"Shared local notes ".repeat(18),status:"reference",byline:"Sam Ray"}));
 state.rows.splice(0,state.rows.length,...refs);
 await directory();await panel.getByLabel("Filter results").selectOption("knowledge");await find("release");
 const rows=panel.locator(".ap-row");await rows.nth(1).waitFor();const field=rows.first().locator(".ap-copy small").first();
 await field.scrollIntoViewIfNeeded();
 const summaryResults=[];
 for(const n of [2,3])for(const extra of ["","Current review. ","Current review notes. "]){
   const summary="Shared local review notes and verified observations. ".repeat(n)+extra+"Alpha";
   summaryResults.push({n,extra,...await field.evaluate((e,s)=>{e.textContent=s;return {clip:e.scrollHeight>e.clientHeight+1,width:e.clientWidth,height:e.clientHeight,scroll:e.scrollHeight};},summary)});
 }
 const phrase="Shared local notes ",n=width===320?6:9,tail=" following unchanged words ".repeat(12);
 const prefixText=phrase.repeat(n),found=[],candidates=[];
 for(let len=prefixText.length-17;len<=prefixText.length+2;len++){
   const prefix=(prefixText+"xx").slice(0,len);
   const measure=async ch=>field.evaluate((el,[prefix,ch,tail])=>{
     el.textContent=prefix+ch+tail;const t=el.firstChild,r=new Range(),box=el.getBoundingClientRect();
     r.setStart(t,prefix.length);r.setEnd(t,prefix.length+1);const q=r.getBoundingClientRect();
     return {clip:el.scrollHeight>el.clientHeight+1,inside:q.height>0&&q.bottom<=box.bottom+.5,
       rect:[q.left,q.right,q.top,q.bottom],box:[box.left,box.right,box.top,box.bottom]};
   },[prefix,ch,tail]);
   const a=await measure("A");
   if(!a.clip||!a.inside){candidates.push({len,a});continue;}
   const pixelsA=await field.screenshot({animations:"disabled"}),b=await measure("B");
   const pixelsB=await field.screenshot({animations:"disabled"});
   const same=pixelsA.equals(pixelsB);
   candidates.push({len,a,b,same});
   if(b.clip&&b.inside&&same)found.push({len,prefix});
 }
 console.log("FIND_HOSTED_CALIBRATION",JSON.stringify({width,summaryResults,found,candidates}));
 assert.ok(found.length>0,"actual vertical-line glyph but identical native paint");
});
