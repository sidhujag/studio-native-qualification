
// Qualification-only mounted synthetic camera and presentation; no real device,
// provider, network or peer. Existing screenCall uses Chromium fake media.
for(const [width,height,dir] of [[240,180,"rtl"],[320,240,"ltr"]]) test("Mounted live preview caption in short actual call "+width+" "+dir,async t=>{
  const {p,posts}=await screenCall(t,{width,mode:"camera",motion:{portrait:"p01"}});
  await p.evaluate(dir=>document.documentElement.dir=dir,dir);
  await callUpdate(p,{agent_camera_id:"camera1",agent_camera:true});
  await p.locator(".call-room canvas").waitFor();
  await p.locator("#share-camera").click();
  await p.waitForFunction(()=>probe.video()===probe.cameras[0]&&document.querySelector(".call-preview video")?.videoWidth);
  await callUpdate(p,{presentation_id:"short-caption-sheet",presentation:{title:"Fictional sheet",steps:[{title:"One",text:"Example"}]}});
  await p.locator(".stage-player").waitFor();
  await p.setViewportSize({width,height});
  const preview=p.locator(".call-preview");await preview.scrollIntoViewIfNeeded();
  await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  await preview.locator("video").evaluate(e=>e.style.visibility="hidden");
  try{
    const read=()=>preview.evaluate(e=>{const b=e.getBoundingClientRect(),s=getComputedStyle(e,"::after"),d=e.closest("#detail"),bar=e.closest("#call-bar"),v=e.querySelector("video"),c=document.createElement("canvas").getContext("2d");c.font=s.font;return {rect:b.toJSON(),video:v.getBoundingClientRect().toJSON(),bar:bar.getBoundingClientRect().toJSON(),tools:document.querySelector("#call-tools").getBoundingClientRect().toJSON(),scroll:[bar.scrollTop,bar.scrollHeight,bar.clientHeight,scrollY],keyboard:d.classList.contains("keyboard"),layout:getComputedStyle(bar).display,content:s.content,offset:[s.left,s.bottom,s.padding,s.lineHeight],fontSize:parseFloat(s.fontSize),origin:b.left+parseFloat(s.left)+parseFloat(s.paddingLeft),advances:[...["Y","Yo","You"].map(t=>c.measureText(t).width)],hit:e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))};});
    const mutate=async props=>p.evaluate(props=>{
      const selector="#detail:not(.keyboard) #chat-main #call-bar.live:has(#hangup:not([hidden])) #call-visual:has(#call-presentation:not([hidden])) .call-preview::after";
      const found=[];
      function walk(rules){for(const r of rules){if(r.selectorText===selector)found.push(r);if(r.cssRules)walk(r.cssRules)}}
      for(const sheet of document.styleSheets){if(!sheet.href||!sheet.href.includes("call-media.css"))continue;walk(sheet.cssRules)}
      if(found.length!==1)throw Error("Expected one existing short live caption CSS rule: "+found.length);
      const rule=found[0],old=rule.style.cssText;
      if(typeof props==="string")rule.style.cssText=props;
      else for(const [key,value] of Object.entries(props))rule.style.setProperty(key,value,"important");
      return old;
    },props);
    async function raster(){const g=await read();const b=g.rect,clip={x:Math.floor(b.left),y:Math.floor(b.top),width:Math.ceil(b.right)-Math.floor(b.left),height:Math.ceil(b.bottom)-Math.floor(b.top)},shot=()=>p.screenshot({clip,scale:"css",animations:"disabled",caret:"hide"}),a=await shot();
      const mask=await mutate({color:"transparent"});let off;
      try{assert.deepEqual(await read(),g);off=await shot()}finally{await mutate(mask)}
      const ink=await p.evaluate(async({a,off,g,clip})=>{async function dec(s){const i=new Image();i.src="data:image/png;base64,"+s;await i.decode();const c=document.createElement("canvas");c.width=i.naturalWidth;c.height=i.naturalHeight;const ctx=c.getContext("2d");ctx.drawImage(i,0,0);return ctx.getImageData(0,0,c.width,c.height)}const [u,v]=await Promise.all([dec(a),dec(off)]),counts=[0,0,0];let lo=Infinity,hi=-Infinity;for(let i=0;i<u.data.length;i+=4){const delta=Math.max(...[0,1,2].map(k=>Math.abs(u.data[i+k]-v.data[i+k])));if(delta<=32)continue;const x=clip.x+(i/4%u.width);lo=Math.min(lo,x);hi=Math.max(hi,x);const j=g.advances.findIndex(end=>x+.5<g.origin+end);if(j>=0)counts[j]++}return {counts,width:hi>=lo?hi-lo+1:0};},{a:a.toString("base64"),off:off.toString("base64"),g,clip});
      return {g,ink};
    }
    const next=await raster();
    const oldCSS=await mutate({bottom:"5px",left:"5px",padding:"2px 5px","line-height":"inherit"});
    let old;try{old=await raster()}finally{await mutate(oldCSS)}
    const restored=await read();
    console.log("MOUNTED_LIVE_PREVIEW_CAPTION",JSON.stringify({width,height,dir,old,next,restored}));
    assert.equal(next.g.keyboard,false);assert.equal(next.g.layout,"grid");assert.equal(next.g.content,'"You"');assert.equal(next.g.offset[0],"0px");assert.equal(next.g.offset[1],"0px");assert.equal(old.g.offset[0],"5px");
    for(const k of ["rect","video","bar","tools","scroll"])assert.deepEqual(old.g[k],next.g[k]);assert.deepEqual(restored,next.g);
    assert.ok(next.g.hit&&next.ink.counts.every(n=>n>0)&&next.ink.width>=Math.floor(next.g.advances[2])-3,"All three caption glyphs have actual visible ink");
    assert.ok(posts.filter(x=>x.body.action==="start").length===1);
  }finally{await preview.locator("video").evaluate(e=>e.style.removeProperty("visibility"))}
  await p.locator("#hangup").click();
});
