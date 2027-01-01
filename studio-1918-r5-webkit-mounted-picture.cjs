
// Qualification-only native mounted actual synthetic camera + presentation.
// Native WebKit synthetic canvas stream in existing screenCall; no real device permission, provider or actual camera hardware claim.
// Pixel decoding stays in Node (PNG), app CSP remains unchanged.
function pass1918Png(buffer){
 const zlib=require("node:zlib");assert.equal(buffer.subarray(0,8).toString("hex"),"89504e470d0a1a0a");
 let at=8,w,h,channels,parts=[];while(at<buffer.length){const len=buffer.readUInt32BE(at),kind=buffer.toString("ascii",at+4,at+8),data=buffer.subarray(at+8,at+8+len);at+=12+len;
  if(kind==="IHDR"){w=data.readUInt32BE(0);h=data.readUInt32BE(4);assert.equal(data[8],8);channels=data[9]===6?4:data[9]===2?3:0;assert.ok(channels);assert.equal(data[12],0);}
  if(kind==="IDAT")parts.push(data);if(kind==="IEND")break;
 }
 const scan=zlib.inflateSync(Buffer.concat(parts)),stride=w*channels,pixels=Buffer.alloc(stride*h);assert.equal(scan.length,(stride+1)*h);
 const paeth=(a,b,c)=>{const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);return pa<=pb&&pa<=pc?a:pb<=pc?b:c};
 for(let y=0;y<h;y++){const filter=scan[y*(stride+1)];assert.ok(filter<=4);for(let x=0;x<stride;x++){const i=y*stride+x,a=x>=channels?pixels[i-channels]:0,b=y?pixels[i-stride]:0,c=y&&x>=channels?pixels[i-stride-channels]:0;pixels[i]=(scan[y*(stride+1)+1+x]+[0,a,b,Math.floor((a+b)/2),paeth(a,b,c)][filter])&255;}}
 return {w,h,channels,pixels};
}

for(const [width,height,dir,keyboard] of [[240,118,"ltr",false],[240,118,"rtl",false],[320,240,"ltr",true],[320,240,"rtl",true]])
test("Mounted R4 live caption and picture "+[width,height,dir,keyboard].join(" "),async t=>{
 const {p,posts}=await screenCall(t,{width,mode:"camera canvas",motion:{portrait:"p01"}});
 assert.equal(p.context().browser().browserType().name(),"webkit");
 await p.evaluate(dir=>document.documentElement.dir=dir,dir);
 await callUpdate(p,{agent_camera_id:"camera1",agent_camera:true});await p.locator(".call-room canvas").waitFor();
 await p.locator("#share-camera").click();await p.waitForFunction(()=>probe.video()===probe.cameras[0]&&document.querySelector(".call-preview video")?.videoWidth);
 await callUpdate(p,{presentation_id:"short-caption-sheet",presentation:{title:"Fictional sheet",steps:[{title:"One",text:"Example"}]}});
 await p.locator(".stage-player").waitFor();
 assert.deepEqual(await p.locator(".call-preview video").evaluate(v=>[v.videoWidth,v.videoHeight]),[640,480],"native synthetic source dimensions");
 if(keyboard){
   // Existing mounted test's virtual viewport models keyboard geometry.
   // Product chooses the class; no direct class or fake focus injection.
   await p.setViewportSize({width,height:760});await p.fill("#draft","Keep draft");
   await p.evaluate(height=>{Object.defineProperties(visualViewport,{height:{configurable:true,value:height},offsetTop:{configurable:true,value:36}});visualViewport.dispatchEvent(new Event("resize"));},height);
   await p.waitForSelector("#detail.keyboard");
 }else await p.setViewportSize({width,height});
 const preview=p.locator(".call-preview"),video=preview.locator("video"),port=p.locator("#call-visual");await preview.scrollIntoViewIfNeeded();
 await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
 const measure=()=>preview.evaluate(e=>{
   const bar=e.closest("#call-bar"),port=e.closest("#call-visual"),detail=e.closest("#detail"),s=getComputedStyle(e,"::after"),box=n=>n.getBoundingClientRect().toJSON(),v=e.querySelector("video"),c=document.createElement("canvas").getContext("2d");c.font=s.font;
   const controls=[...bar.querySelectorAll("button")].filter(b=>b.getClientRects().length).map(b=>{const r=box(b);return {id:b.id,rect:r,hit:b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}});
   return {preview:box(e),video:box(v),visual:box(port),bar:box(bar),detail:box(detail),room:box(port.querySelector(".call-room")),stage:box(port.querySelector("#call-presentation")),tools:box(bar.querySelector("#call-tools")),controls,scroll:[bar.scrollTop,bar.scrollHeight,bar.clientHeight,port.scrollTop,scrollX,scrollY],keyboard:detail.classList.contains("keyboard"),layout:getComputedStyle(bar).display,previewLayout:getComputedStyle(e).display,pseudo:{position:s.position,content:s.content,font:s.font,fontSize:s.fontSize,background:s.backgroundColor,width:s.width,height:s.height,advance:["Y","Yo","You"].map(t=>c.measureText(t).width)},radius:getComputedStyle(e).borderRadius,videoRadius:getComputedStyle(v).borderRadius,focus:document.activeElement?.id,draft:document.querySelector("#draft").value,videoPlaying:!!v.videoWidth};
 });
 const selector=keyboard?"#detail.keyboard #chat-main #call-bar.live:has(#hangup:not([hidden])) #call-visual:has(#call-presentation:not([hidden])) .call-preview::after":"#detail:not(.keyboard) #chat-main #call-bar.live:has(#hangup:not([hidden])) #call-visual:has(#call-presentation:not([hidden])) .call-preview::after";
 const captionMask=async value=>p.evaluate(({selector,value})=>{const found=[];function walk(rules){for(const r of rules){if(r.selectorText===selector)found.push(r);if(r.cssRules)walk(r.cssRules)}}for(const sheet of document.styleSheets)if(sheet.href?.includes("call-media.css"))walk(sheet.cssRules);if(found.length!==1)throw Error("Expected one actual selector "+found.length);const style=found[0].style,before=style.cssText;if(value===null)style.setProperty("visibility","hidden","important");else style.cssText=value;return before;},{selector,value});
 const shot=()=>p.screenshot({scale:"css",caret:"initial",animations:"allow"}),initial=await measure();
 const videoMask=on=>video.evaluate((e,on)=>{if(on){const old=e.style.visibility;e.style.visibility="hidden";return old;}e.style.visibility=on;},on);
 const restoreVideo=old=>video.evaluate((e,old)=>e.style.visibility=old,old);
 async function capture(g,withRef){
   const a=await shot(),v=await videoMask(true);let b,c,d,r,q;
   try{b=await shot();assert.deepEqual(await measure(),g);}finally{await restoreVideo(v)}
   const mask=await captionMask(null);
   try{assert.deepEqual(await measure(),g,"caption visibility preserves real flex flow and controls");c=await shot();const v=await videoMask(true);try{d=await shot();assert.deepEqual(await measure(),g)}finally{await restoreVideo(v)}}finally{await captionMask(mask)}
   if(withRef){
     const old=await port.evaluate(e=>{const o=e.style.overflow;e.style.overflow="visible";return o});const v=await videoMask(true);
     try{assert.deepEqual(await measure(),g,"unclipped matched physical layout");r=await shot();const m=await captionMask(null);try{q=await shot();assert.deepEqual(await measure(),g)}finally{await captionMask(m)}}
     finally{await restoreVideo(v);await port.evaluate((e,old)=>e.style.overflow=old,old);}
   }
   assert.deepEqual(await measure(),g);return [a,b,c,d,r,q];
 }
 let result,g;
 // Existing fake camera frame paused only during measurement; preserve
 // its stream, and restore every synthetic peer/stage visibility.
 await video.evaluate(e=>e.pause());
 await port.locator("canvas").evaluateAll(nodes=>nodes.forEach(n=>{n.dataset.pass1918Visibility=n.style.visibility;n.style.visibility="hidden"}));
 try{
   g=await measure();const bytes=await capture(g,true),images=bytes.map(pass1918Png),[a,b,c,d,r,q]=images;
   for(const x of images)assert.deepEqual([x.w,x.h,x.channels],[a.w,a.h,a.channels]);
   const inside=(r,x,y)=>r.width>0&&r.height>0&&x>=Math.floor(r.left)&&x<Math.ceil(r.right)&&y>=Math.floor(r.top)&&y<Math.ceil(r.bottom),delta=(a,b,i)=>Math.max(...[0,1,2].map(k=>Math.abs(a.pixels[i+k]-b.pixels[i+k])));
   let picture=0,reference=0,visible=0,lost=0,label=0,missing=0,exterior=0,neighbor=0,pictureOverlap=0;const painted=[],pixels=[];
   for(let y=0;y<a.h;y++)for(let x=0;x<a.w;x++){const i=(y*a.w+x)*a.channels,ref=delta(c,d,i),vis=delta(a,b,i),ink=delta(b,d,i),unclip=delta(r,q,i);
     if(inside(g.video,x,y)&&ref>32){picture++;reference+=ref;visible+=vis;if(ref!==vis){lost++;pixels.push({x,y,ref,vis})}}
     if(unclip>32&&ink<=2){missing++;pixels.push({x,y,unclip,ink})}
     if(ink<=32)continue;label++;painted.push({x,y,ink});if(inside(g.video,x,y))pictureOverlap++;if(!inside(g.visual,x,y))exterior++;if([g.room,g.stage,g.tools].some(z=>inside(z,x,y)))neighbor++;
   }
   const xs=painted.map(z=>z.x),ys=painted.map(z=>z.y),minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
   // The static pseudo's actual paint bounds come from native pixels, not
   // an absolute left/top formula. Partition real painted x coordinates by
   // the same native font advance ratios solely to report each glyph's ink.
   const glyphs=[0,0,0];for(const {x} of painted){const j=g.pseudo.advance.findIndex(end=>((x-minX+.5)/(maxX-minX+1))*g.pseudo.advance[2]<end);if(j>=0)glyphs[j]++;}
   result={picture,reference,visible,lost,label,missing,exterior,neighbor,pictureOverlap,glyphs,paintBounds:[minX,maxX,minY,maxY],pixels:pixels.slice(0,24)};
   console.log("MOUNTED_R4_NATIVE_PICTURE",JSON.stringify({width,height,dir,keyboard,initial,g,result}));
 }finally{
   await port.locator("canvas").evaluateAll(nodes=>nodes.forEach(n=>{n.style.visibility=n.dataset.pass1918Visibility;delete n.dataset.pass1918Visibility}));await video.evaluate(e=>e.play());
 }
 assert.deepEqual(await measure(),initial,"complete mounted geometry and controls restored");
 assert.equal(g.keyboard,keyboard);assert.equal(g.pseudo.position,keyboard?"static":"absolute");assert.equal(g.pseudo.content,'"You"');assert.equal(g.pseudo.fontSize,"11px");assert.equal(g.pseudo.background,"rgba(0, 0, 0, 0)");assert.ok(g.videoPlaying);assert.equal(g.radius,g.videoRadius);
 assert.ok(result.picture>0&&result.reference>0&&result.label>0&&result.glyphs.every(n=>n>0));assert.equal(result.visible,result.reference,"full actual native picture signal remains with caption");assert.equal(result.lost,0);assert.equal(result.pictureOverlap,0);assert.equal(result.missing,0);assert.equal(result.exterior,0);assert.equal(result.neighbor,0);
 if(keyboard){assert.equal(g.focus,"draft");assert.equal(g.draft,"Keep draft");await p.evaluate(()=>{delete visualViewport.height;delete visualViewport.offsetTop;visualViewport.dispatchEvent(new Event("resize"));});}
 assert.equal(posts.filter(x=>x.body.action==="start").length,1);await p.locator("#hangup").click();
});
