
for(const width of [320,1180])for(const mode of ["required null","optional null","optional omission","required false","restricted enum"])test("Provider nullable boolean · "+mode+" at "+width,async t=>{
 const p=await mount(t,width);
 await p.evaluate(mode=>{
   Object.assign(fx.tool.inputSchema.properties,{ready:{title:"Ready",type:["boolean","null"],...(mode==="restricted enum"?{enum:[true,false]}:{})}});
   if(mode.startsWith("required"))fx.tool.inputSchema.required.push("ready");
   fx.open();
 },mode);
 await fill(p);
 const field=p.getByRole("combobox",{name:"Ready",exact:true});await field.waitFor();
 const labels=await field.locator("option").allTextContents();
 console.log("NULLABLE_CHOICES",JSON.stringify({width,mode,labels,initial:await field.inputValue()}));
 assert.equal(await field.inputValue(),"");
 if(mode==="restricted enum")assert.deepEqual(labels,["Use default","true","false"]);
 else if(mode.endsWith("null")){
   assert.equal(labels.filter(s=>s==="null").length,1,"Explicit valid null is a distinct choice, not omitted input");
   await field.selectOption({label:"null"});
 }else if(mode==="required false")await field.selectOption({label:"false"});
 if(mode==="required null"||mode==="required false")assert.ok(await field.evaluate(el=>el.validity.valid));
 await click(p,"Run privately");await p.getByText("Only you in Studio",{exact:true}).waitFor();
 const args=(await calls(p,"call")).map(d=>d.arguments);
 assert.deepEqual(args,[{build:"735",days:30,...(mode.endsWith("null")?{ready:null}:mode==="required false"?{ready:false}:{})}]);
});
