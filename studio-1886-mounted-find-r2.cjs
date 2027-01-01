
for(const width of [320,1180])for(const kind of ["method","solution","tool"])test("Shared reference fallback mounted across Find and Knowledge · "+kind+" "+width,async t=>{
 const {p,panel,directory,find,state,calls,button}=await mount(t,width,760);
 const source=state.rows.find(row=>row.kind===kind),expected=kind==="solution"?"Field report":kind==="tool"?"Tool":"Note";
 source.title="\u2800";state.rows.splice(0,state.rows.length,source);
 await directory();await find();const row=panel.locator(".ap-row");await row.waitFor();assert.equal(await row.count(),1);
 assert.equal(await row.locator(".ap-copy strong").textContent(),expected);
 assert.equal(await row.getAttribute("data-return-key"),JSON.stringify([kind,source.id]));
 await row.press("Enter");
 const detail=panel.getByRole("region",{name:expected,exact:true});
 const title=detail.getByRole("heading",{name:expected,exact:true,level:3});await title.waitFor();assert.equal(await title.textContent(),expected);
 await detail.getByText("Current text for "+source.id,{exact:true}).waitFor();
 await button("Open in Knowledge").press("Enter");const reader=p.locator("#knowledge-detail");await reader.locator("h3").waitFor();
 assert.equal(await reader.locator("h3").textContent(),expected);assert.ok((await reader.locator(".kb-intro > small.kb-meta").textContent()).includes(source.id));
 assert.equal(source.title,"\u2800");assert.ok(calls.filter(d=>d.action==="knowledge").length>=2);
 assert.ok(calls.filter(d=>d.action==="knowledge").every(d=>d.key===source.id));assert.ok(calls.every(d=>["catalog","discover","knowledge"].includes(d.action)));
});
