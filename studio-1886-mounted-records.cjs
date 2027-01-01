
for(const width of [320,1180])for(const mode of ["no data","null title","different route"])test("Generic result title and summary boundary · "+mode+" "+width,async t=>{
 const item={kind:"note",key:"note:111",title:mode==="null title"?null:"Fictional route",summary:"Route 7",body:"Route 72 is suspended. Use Route 7 instead."};
 const data=mode==="no data"?null:item,p=await mount(t,width,{summary:"Provider result",data});
 assert.equal(await p.locator(".ap-answer").textContent(),"Provider result");
 if(mode==="no data")assert.equal(await p.locator(".ap-values,.ap-article,.ap-json").count(),0);
 else{
   if(mode==="null title"){
     assert.equal(await p.locator(".ap-article,.ap-result h4").count(),0);
     const value=p.locator(".ap-values dt").filter({hasText:/^Title$/}).locator("xpath=following-sibling::dd[1]");
     assert.equal(await value.innerText(),"Not provided");
   }else assert.deepEqual(await p.locator(".ap-article > p").allTextContents(),[item.summary,item.body]);
   await p.locator(".ap-json summary").click();assert.deepEqual(JSON.parse(await p.locator(".ap-json pre").textContent()),data);
 }
 assert.deepEqual(await p.evaluate(()=>actions),["tools","describe","call"]);
});
