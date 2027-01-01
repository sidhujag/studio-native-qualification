
// Qualification-only native mounted actual synthetic camera + presentation.
// Chromium fake media is existing screenCall; no real devices/providers.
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
for(const [width,height,dir,keyboard] of [[240,118,"ltr",false],[240,118,"rtl",false],[320,328,"ltr",true],[320,328,"rtl",true]])
test("Mounted R3 live short caption exact aperture "+[width,height,dir,keyboard].join(" "),async t=>{
 const {p,posts}=await screenCall(t,{width,mode:"camera",motion:{portrait:"p01"}});
 await p.evaluate(dir=>document.documentElement.dir=dir,dir);
 await callUpdate(p,{agent_camera_id:"camera1",agent_camera:true});await p.locator(".call-room canvas").waitFor();
 await p.locator("#share-camera").click();await p.waitForFunction(()=>probe.video()===probe.cameras[0]&&document.querySelector(".call-preview video")?.videoWidth);
 await callUpdate(p,{presentation_id:"short-caption-sheet",presentation:{title:"Fictional sheet",steps:[{title:"One",text:"Example"}]}});
 await p.locator(".stage-player").waitFor();
 if(keyboard){
   // Existing mounted viewport fixture models OS keyboard size; actual app
   // chooses keyboard layout, no class injection or focus substitution.
   await p.setViewportSize({width,height:760});await p.fill("#draft","Keep draft");
   await p.evaluate(height=>{Object.defineProperties(visualViewport,{height:{configurable:true,value:height},offsetTop:{configurable:true,value:36}});visualViewport.dispatchEvent(new Event("resize"));},height);
   await p.waitForSelector("#detail.keyboard");
 }else await p.setViewportSize({width,height});
 const preview=p.locator(".call-preview");await preview.scrollIntoViewIfNeeded();
 await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
 const measure=()=>preview.evaluate(e=>{
   const br=e.closest("#call-bar"),port=e.closest("#call-visual"),detail=e.closest("#detail"),s=getComputedStyle(e,"::after"),box=n=>n.getBoundingClientRect().toJSON(),r=box(e),num=k=>parseFloat(s[k])||0,cn=document.createElement("canvas").getContext("2d");cn.font=s.font;
   const w=num("width")+(s.boxSizing==="border-box"?0:num("paddingLeft")+num("paddingRight")+num("borderLeftWidth")+num("borderRightWidth")),h=num("height")+(s.boxSizing==="border-box"?0:num("paddingTop")+num("paddingBottom")+num("borderTopWidth")+num("borderBottomWidth")),left=r.left+num("left"),top=r.bottom-num("bottom")-h;
   const video=e.querySelector("video"),controls=[...br.querySelectorAll("button")].filter(b=>b.getClientRects().length),visibleControls=controls.map(b=>{const r=box(b);return {id:b.id,rect:r,hit:b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}});
   return {r,video:box(video),radius:getComputedStyle(e).borderRadius,videoRadius:getComputedStyle(video).borderRadius,visual:box(port),bar:box(br),detail:box(detail),room:box(port.querySelector(".call-room")),stage:box(port.querySelector("#call-presentation")),tools:box(br.querySelector("#call-tools")),controls:visibleControls,scroll:[br.scrollTop,br.scrollHeight,br.clientHeight,port.scrollTop,scrollX,scrollY],keyboard:detail.classList.contains("keyboard"),layout:getComputedStyle(br).display,content:s.content,font:s.font,fontSize:s.fontSize,display:[s.left,s.bottom,s.padding,s.lineHeight],origin:left+num("paddingLeft")+num("borderLeftWidth"),advances:["Y","Yo","You"].map(t=>cn.measureText(t).width),caption:{left,right:left+w,top,bottom:top+h,width:w,height:h},focus:document.activeElement?.id,draft:document.querySelector("#draft").value,videoPlaying:!!video.videoWidth};
 });
 const selector=keyboard?"#detail.keyboard #call-visual:has(#call-presentation:not([hidden])) .call-preview::after":"#detail:not(.keyboard) #chat-main #call-bar.live:has(#hangup:not([hidden])) #call-visual:has(#call-presentation:not([hidden])) .call-preview::after";
 const cssMutation=async value=>p.evaluate(({selector,value})=>{const found=[];function walk(rules){for(const r of rules){if(r.selectorText===selector)found.push(r);if(r.cssRules)walk(r.cssRules)}}for(const sheet of document.styleSheets)if(sheet.href?.includes("call-media.css"))walk(sheet.cssRules);if(found.length!==1)throw Error("Expected one actual selector "+found.length);const style=found[0].style,before=style.cssText;if(value===null)style.setProperty("color","transparent","important");else style.cssText=value;return before;},{selector,value});
 const initial=await measure();
 const pngShot=()=>controlPixels(p,p,{caret:"hide",animations:"disabled"});
 async function videoMaskStats(){
   const node=preview.locator("video"),r=(await measure()).video,shown=await pngShot(),old=await node.evaluate(e=>{const old=e.style.visibility;e.style.visibility="hidden";return old});let hidden;
   try{hidden=await pngShot()}finally{await node.evaluate((e,old)=>e.style.visibility=old,old)}
   const [a,b]=[shown,hidden].map(pass1918Png);assert.deepEqual([a.w,a.h,a.channels],[b.w,b.h,b.channels]);
   let total=0,strong=0,sum=0,max=0;
   for(let y=Math.max(0,Math.floor(r.top));y<Math.min(a.h,Math.ceil(r.bottom));y++)for(let x=Math.max(0,Math.floor(r.left));x<Math.min(a.w,Math.ceil(r.right));x++){const i=(y*a.w+x)*a.channels,d=Math.max(...[0,1,2].map(k=>Math.abs(a.pixels[i+k]-b.pixels[i+k])));total++;if(d>32)strong++;sum+=d;max=Math.max(max,d);}
   return {total,strong,sum,max};
 }
 const mutateRules=async prior=>p.evaluate(({prior,keyboard})=>{
   const compact="#detail:not(.keyboard) #chat-main #call-bar.live:has(#hangup:not([hidden])) #call-visual:has(#call-presentation:not([hidden])) .call-preview::after";
   const key="#detail.keyboard #call-visual:has(#call-presentation:not([hidden])) .call-preview::after";
   const selectors=["#call-visual:has(#call-presentation:not([hidden])) .call-preview","#call-visual:has(#call-presentation:not([hidden])) .call-preview video","#call-visual:has(#call-presentation:not([hidden])) .call-preview::after","#call-bar.call-pane-wide #call-visual:has(#call-presentation:not([hidden])) .call-preview:dir(rtl)::after",key,compact];
   const found=new Map();function walk(rules){for(const r of rules){if(selectors.includes(r.selectorText)){if(found.has(r.selectorText))throw Error("Duplicate exact R3 rule");found.set(r.selectorText,r)}if(r.cssRules)walk(r.cssRules)}}
   for(const sheet of document.styleSheets)if(sheet.href?.includes("call-media.css"))walk(sheet.cssRules);
   if(found.size!==selectors.length)throw Error("Expected all six actual R3 selectors");
   const snapshot=Object.fromEntries(selectors.map(k=>[k,found.get(k).style.cssText]));
   if(prior===true){for(const k of selectors.slice(0,5))found.get(k).style.cssText="";found.get(compact).style.cssText="bottom:0;left:0;padding:0;line-height:1";}
   else if(prior)for(const k of selectors)found.get(k).style.cssText=prior[k];
   return snapshot;
 },{prior,keyboard});
 // Pause only the existing fake video frame during pixel comparison, not
 // its track. The real product layout, camera and caption stay mounted.
 const picture=preview.locator("video");await picture.evaluate(e=>e.pause());
 let videoStats;
 try{
   const current=await videoMaskStats(),actual=await measure(),prior=await mutateRules(true);
   let old,oldGeometry;try{oldGeometry=await measure();old=await videoMaskStats()}finally{await mutateRules(prior)}
   for(const k of ["r","video","visual","bar","detail","room","stage","tools","scroll","focus","draft"])assert.deepEqual(oldGeometry[k],actual[k],"picture geometry "+k);
   videoStats={old,current,frame:actual.video,captionNow:actual.caption,captionOld:oldGeometry.caption};
   console.log("MOUNTED_R3_VIDEO_PIXELS",JSON.stringify({width,height,dir,keyboard,...videoStats}));
 }finally{await picture.evaluate(e=>e.play());}

 // Temporarily mask animated synthetic media only for screenshot samples;
 // streams, actual controls, dimensions, and product CSS remain unchanged.
 await p.locator("#call-visual :is(canvas,video)").evaluateAll(nodes=>{for(const n of nodes){n.dataset.pass1918Visibility=n.style.visibility;n.style.visibility="hidden"}});
 const shot=()=>controlPixels(p,p,{caret:"hide",animations:"disabled"}),sample=async()=>{const g=await measure(),a=await shot(),old=await cssMutation(null);let b;try{assert.deepEqual(await measure(),g);b=await shot()}finally{await cssMutation(old)}return {g,a,b}};
 let actual,unclipped;
 try{
   actual=await sample();const visual=p.locator("#call-visual"),old=await visual.evaluate(e=>{const old=e.style.overflow;e.style.overflow="visible";return old});
   try{unclipped=await sample()}finally{await visual.evaluate((e,old)=>e.style.overflow=old,old)}
   assert.deepEqual(await measure(),actual.g,"same physical actual geometry restored");
 }finally{
   await p.locator("#call-visual :is(canvas,video)").evaluateAll(nodes=>{for(const n of nodes){n.style.visibility=n.dataset.pass1918Visibility;delete n.dataset.pass1918Visibility}});
 }
 const restored=await measure(),g=actual.g,ref=unclipped.g;
 const same=["r","video","visual","bar","detail","room","stage","tools","controls","scroll","keyboard","layout","caption","origin","advances","font","fontSize","focus","draft","videoPlaying"];
 for(const k of same){assert.deepEqual(ref[k],g[k],"unclipped same "+k);assert.deepEqual(restored[k],initial[k],"restore "+k);}
 const images=[actual.a,actual.b,unclipped.a,unclipped.b].map(pass1918Png),[a,b,u,v]=images;for(const x of images)assert.deepEqual([x.w,x.h,x.channels],[a.w,a.h,a.channels]);
 const counts=[0,0,0],spills=[],misses=[];let reference=0,missing=0,visualOut=0,neighbor=0;const inside=(r,x,y)=>r.width>0&&r.height>0&&x>=Math.ceil(r.left)&&x<Math.floor(r.right)&&y>=Math.ceil(r.top)&&y<Math.floor(r.bottom);
 for(let y=0;y<a.h;y++)for(let x=0;x<a.w;x++){const i=(y*a.w+x)*a.channels,delta=(a,b)=>Math.max(...[0,1,2].map(k=>Math.abs(a.pixels[i+k]-b.pixels[i+k]))),d=delta(a,b),r=delta(u,v);if(r>32){reference++;if(d<=2){missing++;misses.push({x,y,r,d})}}if(d<=32)continue;if(!inside(g.visual,x,y)){visualOut++;spills.push({x,y,d,kind:'visual',a:[...a.pixels.slice(i,i+3)],b:[...b.pixels.slice(i,i+3)]})}if([g.room,g.stage,g.tools].some(z=>inside(z,x,y))){neighbor++;spills.push({x,y,d,kind:'neighbor'})}const j=g.advances.findIndex(end=>x+.5<g.origin+end);if(j>=0)counts[j]++;}
 console.log("MOUNTED_R3_CAPTION",JSON.stringify({width,height,dir,keyboard,initial,g,ref,counts,reference,missing,visualOut,neighbor,spills,misses,videoStats}));
 const intersects=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>.5&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>.5,insideRect=(a,b)=>b.left>=a.left-.5&&b.right<=a.right+.5&&b.top>=a.top-.5&&b.bottom<=a.bottom+.5;
 assert.equal(g.keyboard,keyboard);assert.equal(g.content,'"You"');assert.equal(g.fontSize,"11px");assert.ok(g.videoPlaying);assert.equal(g.videoRadius,g.radius);
 assert.ok([g.visual,g.bar,g.detail].every(z=>insideRect(z,g.caption)));assert.ok([g.room,g.stage,g.tools].every(z=>!intersects(z,g.caption)));
 assert.ok(counts.every(n=>n>0)&&reference>0);assert.equal(missing,0);assert.equal(visualOut,0);assert.equal(neighbor,0);
 if(keyboard){assert.equal(g.focus,"draft");assert.equal(g.draft,"Keep draft");await p.evaluate(()=>{delete visualViewport.height;delete visualViewport.offsetTop;visualViewport.dispatchEvent(new Event("resize"));});}
 assert.equal(posts.filter(x=>x.body.action==="start").length,1);
 await p.locator("#hangup").click();
});
