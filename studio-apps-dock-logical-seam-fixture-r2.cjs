
for(const role of ["owner","participant"])for(const dir of ["ltr","rtl"])
test("Apps dock · native logical chat seam and roundtrip "+role+" "+dir,async t=>{
  const {p,dm,pick,writes,requests}=await mount(t,{role,width:1320,height:846,rasterScreenshot:true});
  const owner=role==="owner";if(owner)await dm();
  await p.evaluate(d=>document.documentElement.dir=d,dir);
  const draft=p.locator(owner?"#draft":".ph-main textarea");
  await draft.fill("Keep this exact draft");await draft.evaluate(e=>e.setSelectionRange(2,8));
  await pick(owner?"#send":".ph-main");
  const host=p.locator(".apps-host"),form=host.locator(".ap-form");
  await p.waitForSelector(".apps-host[open]:not(:modal)");await form.waitFor();
  const exact=await form.elementHandle(),beforeRequests=requests.length;
  async function geometry(){
    return host.evaluate((el,owner)=>{
      const r=el.getBoundingClientRect(),other=document.querySelector(owner?"#chat-body":".ph-main").getBoundingClientRect(),s=getComputedStyle(el);
      return {host:r.toJSON(),other:other.toJSON(),direction:s.direction,left:s.borderLeftWidth,right:s.borderRightWidth,
        start:s.borderInlineStartWidth,end:s.borderInlineEndWidth,color:s.borderInlineStartColor,modal:el.matches(":modal")};
    },owner);
  }
  async function paint(){
    const bytes=await host.screenshot({animations:"disabled",scale:"css",caret:"hide"});
    const raster=await browser.newPage();
    try{return await raster.evaluate(async bytes=>{
      const im=new Image();im.src="data:image/png;base64,"+btoa(bytes.map(b=>String.fromCharCode(b)).join(""));await im.decode();
      const c=document.createElement("canvas");c.width=im.naturalWidth;c.height=im.naturalHeight;const ctx=c.getContext("2d");ctx.drawImage(im,0,0);
      const y=Math.floor(c.height*.63),measure=x=>{const r=ctx.getImageData(x,y-10,1,21).data;return Array.from({length:21},(_,i)=>r[i*4]===41&&r[i*4+1]===54&&r[i*4+2]===50).filter(Boolean).length;};
      return {width:c.width,left:measure(0),right:measure(c.width-1)};
    },[...bytes]);}finally{await raster.close();}
  }
  async function check(){
    const g=await geometry(),pixels=await paint();
    console.log("APP_DOCK_LOGICAL_SEAM",JSON.stringify({role,dir,g,pixels}));
    assert.equal(g.direction,dir);assert.equal(g.modal,false);
    assert.ok(Math.abs(dir==="ltr"?g.host.left-g.other.right:g.host.right-g.other.left)<1,"actual chat and app adjacency");
    assert.deepEqual([g.left,g.right],dir==="ltr"?["1px","0px"]:["0px","1px"]);
    assert.equal(g.start,"1px");assert.equal(g.end,"0px");assert.equal(g.color,"rgb(41, 54, 50)");
    assert.equal(dir==="ltr"?pixels.left:pixels.right,21);assert.ok((dir==="ltr"?pixels.right:pixels.left)<21);
  }
  await check();
  await p.setViewportSize({width:980,height:700});await p.waitForSelector(".apps-host:modal");
  const modal=await geometry();assert.equal(modal.modal,true);
  assert.ok(await exact.evaluate(el=>el.isConnected));
  await p.setViewportSize({width:1320,height:846});await p.waitForSelector(".apps-host[open]:not(:modal)");
  assert.ok(await exact.evaluate(el=>el.isConnected));await check();
  assert.equal(await draft.inputValue(),"Keep this exact draft");assert.deepEqual(await draft.evaluate(e=>[e.selectionStart,e.selectionEnd]),[2,8]);
  assert.equal(requests.length,beforeRequests);assert.deepEqual(writes,[]);
});
