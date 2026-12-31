
for(const width of [240])for(const dir of ["ltr","rtl"])
test("Workspace and Resources · actual visible Tab retry origin "+width+" "+dir,async t=>{
 const {p,user,handlers,open,reads,posts}=await portal(t,{width});Object.assign(user,{conversations:true,briefing:true});
 handlers.briefing=()=>({items:[],threads:[],retired:[]});
 const info={revision:0,configured:false},inventory={servers:{sample:{...info,label:"Fictional workspace"}},providers:{clore:{...info},runpod:{...info},agentmail:{...info},botsinbox:{...info}}};
 handlers.resources=()=>inventory;handlers.resource=()=>{throw Error("Unexpected resource mutation");};
 await p.setViewportSize({width,height:340});await open();
 await p.evaluate(dir=>{
  document.documentElement.dir=dir;const mast=document.querySelector(".mast"),row=document.querySelector("#resources > .row"),nodes=[mast,...mast.querySelectorAll("*"),row,...row.querySelectorAll("*")],sizes=nodes.map(e=>parseFloat(getComputedStyle(e).fontSize));
  nodes.forEach((e,i)=>e.style.setProperty("font-size",sizes[i]*3+"px","important"));
 },dir);
 const prefs=p.locator("#prefs"),refresh=p.locator("#resource-refresh"),status=p.locator("#resource-status");
 await p.locator(".mast .brand").focus();for(let i=0;i<10&&!await prefs.evaluate(e=>e===document.activeElement);i++)await p.keyboard.press("Tab");
 assert.ok(await prefs.evaluate(e=>e===document.activeElement));await p.keyboard.press("Enter");await p.waitForSelector('#settings[data-ready="true"]');
 const measure=target=>target.evaluate(async e=>{
  const g=(await import("/ui.js")).elementPlacement(e),b=e.getBoundingClientRect(),c=g?.clip;
  const l=Math.max(b.left,c?.left??0,0),r=Math.min(b.right,c?.right??innerWidth,innerWidth),t=Math.max(b.top,c?.top??0,0),d=Math.min(b.bottom,c?.bottom??innerHeight,innerHeight);
  const n=[...e.childNodes].find(n=>n.nodeType===Node.TEXT_NODE&&n.data.trim()),lines=new Set(),glyphs=[];
  if(n)for(const m of n.data.matchAll(/\S/gu)){const q=new Range();q.setStart(n,m.index);q.setEnd(n,m.index+m[0].length);for(const v of q.getClientRects())if(v.width&&v.height){lines.add(Math.round(v.top));glyphs.push(v);}}
  return {rect:b.toJSON(),clip:c,lines:lines.size,ink:glyphs.length>0&&glyphs.every(x=>x.left>=b.left-1&&x.right<=b.right+1&&x.left>=0&&x.right<=innerWidth+1),focus:e===document.activeElement,keyboard:e.matches(":focus-visible"),hit:r>l&&d>t&&e.contains(document.elementFromPoint((l+r)/2,(t+d)/2)),overflow:document.documentElement.scrollWidth-innerWidth};
 });
 const launch=await measure(prefs);assert.ok(launch.focus&&launch.keyboard&&launch.hit&&launch.ink&&launch.lines===1&&launch.overflow<=1,JSON.stringify(launch));
 const summary=p.locator("#resources > summary");await summary.press("Enter");await p.waitForSelector("#resource-body");
 const prior=reads.filter(op=>op==="resources").length;handlers.resources=()=>"drop";
 for(let i=0;i<10&&!await refresh.evaluate(e=>e===document.activeElement);i++)await p.keyboard.press("Tab");
 const origin=await measure(refresh);console.log("PASS125_COMBINED_RETRY_ORIGIN",JSON.stringify({width,dir,origin}));
 assert.ok(origin.focus&&origin.keyboard&&origin.hit&&origin.ink&&origin.lines===1&&origin.overflow<=1,JSON.stringify(origin));
 await p.keyboard.press("Enter");await p.waitForSelector("#resource-refresh:enabled");await p.waitForSelector("#resource-body",{state:"hidden"});
 assert.equal(await status.textContent(),"Could not load Resources. Refresh to try again.");
 const retry=await measure(refresh);console.log("PASS125_COMBINED_NATIVE_TAB_READER",JSON.stringify({width,dir,launch,retry}));
 assert.ok(retry.focus&&retry.keyboard&&retry.hit&&retry.ink&&retry.lines===1&&retry.overflow<=1,JSON.stringify(retry));
 handlers.resources=()=>inventory;await p.keyboard.press("Enter");await p.waitForSelector("#resource-body");
 assert.equal(await status.textContent(),"");assert.ok(await refresh.evaluate(e=>e===document.activeElement));
 assert.equal(reads.filter(op=>op==="resources").length,prior+2);assert.ok(!reads.includes("messages")&&!reads.includes("conversation"));assert.deepEqual(posts,[]);
});
