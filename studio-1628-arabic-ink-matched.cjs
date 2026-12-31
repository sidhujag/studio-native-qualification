
for(const scale of [1,3])for(const dir of ["ltr","rtl"])
test("Board ordinary Arabic combining grapheme preserves unclipped ink "+scale+"x "+dir,async t=>{
  const p=await setup(t,1180,760,scale,dir,"ready");
  await p.evaluate(people=>make(people),[member("أَ")]);
  const owner=p.locator(".team-owner"),mark=p.locator(".team-face-mark");
  await owner.scrollIntoViewIfNeeded();
  assert.equal(await mark.textContent(),"أَ");
  await positiveMark(p);
  const full=()=>p.screenshot({scale:"css",animations:"disabled",caret:"hide"});
  const before=await geometry(p),image=await full(),style=await mark.evaluate(e=>{const old=e.style.cssText;e.style.clipPath="none";return old;});
  try{
    assert.deepEqual(await geometry(p),before);
    const delta=await rasterChange(p,image,await full());
    assert.ok(delta.sameSize&&!delta.alphaChanged&&delta.maxRGB<=2,JSON.stringify(delta));
  }finally{await mark.evaluate((e,old)=>e.style.cssText=old,style);}
});

for(const dir of ["ltr","rtl"])
test("Board giant combining and ZWJ decoration stays inside actual card "+dir,async t=>{
  const p=await setup(t,320,760,3,dir,"attention");
  const combining="A"+"\u0302".repeat(24)+" Name";
  for(const name of [combining,giant]){
    assert.ok([...name].length<=64&&name.length<=64);
    await p.evaluate(people=>make(people),[member(name),member("Sam")]);
    await p.locator(".team-owner").scrollIntoViewIfNeeded();
    const g=await geometry(p);assert.deepEqual(g.names,[name,"& Sam"]);
    assert.ok(g.within&&g.faceWithin&&g.scroll<=1&&g.label.width>=40,JSON.stringify(g));
    await positiveMark(p);
  }
});
