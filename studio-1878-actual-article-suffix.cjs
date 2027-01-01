
for(const width of [320,1180])for(const inline of [false,true])for(const [mode,summary,body,expected] of [
 ["multilingual LF","العربية!\nשלום?","العربية!\nשלום?",["العربية!\nשלום?"]],
 ["CRLF","Alpha\r\nBeta","Alpha\r\nBeta",["Alpha\r\nBeta"]],
 ["tab NBSP","Alpha\tBeta\u00a0Gamma","Alpha\tBeta\u00a0Gamma",["Alpha\tBeta\u00a0Gamma"]],
 ["normalized clipped","Alpha Beta…","Alpha\nBeta Gamma",["Alpha\nBeta Gamma"]],
 ["distinct abstract","Overview with context","Alpha\nBeta",["Overview with context","Alpha\nBeta"]]
])test("Actual reading article · raw summary/body "+mode+" "+width+" "+(inline?"saved":"direct"),async t=>{
 const data={title:"Fictional reading",summary,body,key:"note:17"};
 const p=await mount(t,width,{summary:"Fictional evidence",data},{inline});
 if(inline){
   await p.locator(".ap-open").click();
 }
 const article=p.locator(".apps-host .ap-article");await article.waitFor();
 assert.equal(await article.count(),1);
 assert.equal(await article.locator("h4").textContent(),data.title);
 assert.deepEqual(await article.locator(":scope > p").allTextContents(),expected);
 assert.ok(await article.locator(":scope > p").last().isVisible());
 assert.equal(await article.locator("button,a,img,script").count(),0);
 const raw=p.locator(".apps-host .ap-json");await raw.locator("summary").click();
 assert.deepEqual(JSON.parse(await raw.locator("pre").textContent()),data);
 const calls=await p.evaluate(()=>actions);
 assert.deepEqual(calls,inline?["shared","catalog"]:["tools","describe","call"]);
 console.log("ACTUAL_ARTICLE_RAW",JSON.stringify({width,inline,mode,expected,calls}));
});
