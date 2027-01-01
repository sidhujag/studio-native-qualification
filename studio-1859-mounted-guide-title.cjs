

for(const width of [320,1180])for(const mode of ["singleton","collision"])
test("Find actual mounted blank guide fallback preserves exact reference "+width+" "+mode,async t=>{
 const {p,panel,directory,find,state,calls,button}=await mount(t,width,760);
 const sample=state.rows.find(r=>r.kind==="guide"),titles=mode==="singleton"?["\u2800"]:["\u2800","\u200b","\u115f","\u1160","Guide"];
 const refs=titles.map((title,i)=>({...sample,id:"guide:"+(101+i)+":1",reference:"guide:"+(101+i)+":1",
   title,description:"Same public fictional reference summary",source:"https://example.invalid/reference",status:"reference",byline:"Lin"}));
 state.rows.splice(0,state.rows.length,...refs);
 state.knowledgeDetails=Object.fromEntries(refs.map(r=>[r.id,{body:"Same complete fictional guide body."}]));
 await directory();await panel.getByLabel("Filter results").selectOption("knowledge");await find("release");
 const rows=panel.locator(".ap-row");await rows.nth(refs.length-1).waitFor();
 assert.equal(await rows.count(),refs.length);
 for(const [i,ref] of refs.entries()){
   const row=rows.nth(i),mark=mode==="collision"?"Reference "+ref.id:"";
   await row.scrollIntoViewIfNeeded();
   assert.equal(await row.locator(".ap-copy strong").innerText(),"Guide");
   assert.deepEqual(await row.locator(".ap-find-reference").allTextContents(),mark?[mark]:[]);
   assert.equal(await row.getAttribute("data-return-key"),JSON.stringify(["guide",ref.id]));
   const visible=await row.locator(".ap-copy strong").evaluate(e=>{
      const q=new Range();q.selectNodeContents(e);
      const glyph=[...q.getClientRects()].filter(r=>r.width&&r.height);
      return glyph.length>0&&glyph.every(r=>e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)));
   });
   assert.ok(visible,"Readable fallback must have hittable inline geometry");
   await row.press("Enter");
   const detail=panel.locator(".ap-content"),region=panel.getByRole("region",{name:mark?"Guide · "+mark:"Guide",exact:true});
   await detail.getByRole("heading",{name:"Guide",exact:true}).waitFor();
   await region.waitFor();assert.deepEqual(await detail.locator(".ap-match-reference").allTextContents(),mark?[mark]:[]);
   assert.ok(await detail.getByText("Same complete fictional guide body.",{exact:true}).isVisible());
   assert.equal(state.rows[i].title,titles[i],"Raw fixture title must not be rewritten");
   await button("Back").press("Enter");await rows.nth(i).waitFor();
   assert.ok(await rows.nth(i).evaluate(e=>e===document.activeElement));
 }
 assert.deepEqual(calls.filter(c=>c.action==="knowledge").map(c=>c.key),refs.map(r=>r.id));
 assert.ok(calls.every(c=>["catalog","discover","knowledge"].includes(c.action)));
 console.log("FIND_BLANK_GUIDES",JSON.stringify({width,mode,refs:refs.map(r=>({id:r.id,title:r.title})),calls}));
});
