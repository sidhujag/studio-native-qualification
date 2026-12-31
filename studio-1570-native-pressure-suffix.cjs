
for(const [width,height,scale] of [[240,320,3]])for(const dir of ["ltr","rtl"])
test("Resources refresh · actual word width diagnostic "+[width,height,scale,dir].join(" "),async t=>{
 const {p,inventory,handlers,reads,posts}=await resourcesPage(t,{width});
 await p.setViewportSize({width,height});
 await p.evaluate(({scale,dir})=>{
  document.documentElement.dir=dir;const row=document.querySelector("#resources > .row"),nodes=[row,...row.querySelectorAll("*")];
  const sizes=nodes.map(e=>parseFloat(getComputedStyle(e).fontSize));nodes.forEach((e,i)=>e.style.setProperty("font-size",sizes[i]*scale+"px","important"));
 },{scale,dir});
 const refresh=p.locator("#resource-refresh"),status=p.locator("#resource-status"),text="Could not load Resources. Refresh to try again.";
 const before=reads.filter(op=>op==="resources").length;
 handlers.resources=()=>"drop";handlers.resource=()=>{throw Error("Unexpected mutation");};
 await refresh.focus();await p.keyboard.press("Enter");
 await p.waitForSelector("#resource-refresh:enabled");await p.waitForSelector("#resource-body",{state:"hidden"});
 await p.waitForFunction(text=>document.getElementById("resource-status").textContent===text,text);
 const actual=await status.evaluate(async e=>{
  const button=document.getElementById("resource-refresh"),r=e.getBoundingClientRect(),b=button.getBoundingClientRect(),row=e.parentElement.getBoundingClientRect();
  const wordRects=el=>{const text=el.firstChild,range=new Range(),words=[];let i=0;for(const word of text.data.split(/\s+/)){
    const glyphs=[];for(let k=0;k<word.length;k++){range.setStart(text,i+k);range.setEnd(text,i+k+1);const g=range.getBoundingClientRect();glyphs.push({left:g.left,right:g.right,top:g.top,bottom:g.bottom,width:g.width,height:g.height});}
    words.push({word,glyphs,lines:new Set(glyphs.map(g=>Math.round(g.top))).size});i+=word.length+1;
  }return words;};
  const words=wordRects(e),retry=wordRects(button),aperture=(el,rect,items)=>items.flatMap(w=>w.glyphs).every(g=>g.width>0&&g.height>0&&g.left>=Math.max(rect.left,0)-1&&g.right<=Math.min(rect.right,innerWidth)+1);
  const g=(await import("/ui.js")).elementPlacement(button),clip=g?.clip;
  const hit=clip&&button.contains(document.elementFromPoint((Math.max(b.left,clip.left)+Math.min(b.right,clip.right))/2,(Math.max(b.top,clip.top)+Math.min(b.bottom,clip.bottom))/2));
  const style=getComputedStyle(button),ctx=document.createElement("canvas").getContext("2d");
  ctx.font=[style.fontWeight,style.fontSize,style.fontFamily].join(" ");
  return {naturalWidth:ctx.measureText(button.textContent).width,buttonPadding:[style.paddingLeft,style.paddingRight],buttonClient:button.clientWidth,
   flex:[style.flexBasis,style.flexShrink,style.maxInlineSize],status:r.toJSON(),button:b.toJSON(),row:row.toJSON(),font:parseFloat(getComputedStyle(e).fontSize),words:words.map(w=>[w.word,w.lines]),
   retry:retry.map(w=>[w.word,w.lines]),ink:aperture(e,r,words)&&aperture(button,b,retry),overflow:document.documentElement.scrollWidth-innerWidth,focus:button===document.activeElement,keyboard:button.matches(":focus-visible"),hit};
 });
 console.log("PASS124_RESOURCE_RETRY",JSON.stringify({width,height,scale,dir,actual}));
 assert.ok(actual.ink&&actual.overflow<=1&&actual.focus&&actual.keyboard&&actual.hit,JSON.stringify(actual));
 // A short ordinary word that fits a full row should not fracture into
 // letters merely to share a row with the Refresh control.
 assert.equal(actual.words.find(w=>w[0]==="Could")[1],1,JSON.stringify(actual));
 assert.equal(actual.retry[0][1],1,JSON.stringify(actual));
 assert.equal(await status.textContent(),text);
 handlers.resources=()=>inventory;await p.keyboard.press("Enter");await p.waitForSelector("#resource-body");
 assert.equal(await status.textContent(),"");assert.ok(await refresh.evaluate(e=>e===document.activeElement));
 assert.equal(reads.filter(op=>op==="resources").length,before+2);assert.deepEqual(posts,[]);
});

for(const [width,height,scale] of [[568,340,2],[568,340,3],[750,340,3]])for(const dir of ["ltr","rtl"])
test("Workspace journey · widened enlarged exact keyboard route and short return "+[width,height,scale,dir].join(" "),async t=>{
 const {p,user,handlers,open,board,reads,posts}=await boardDesk(t,width);user.apps=false;
 await p.setViewportSize({width,height});await open();await board.locator(".team-card").first().waitFor();
 await p.evaluate(({scale,dir})=>{
  document.documentElement.dir=dir;
  const nodes=[...document.querySelectorAll(".mast,.mast *,#workspace-work,#workspace-work *,#work-back")],sizes=nodes.map(e=>parseFloat(getComputedStyle(e).fontSize));
  nodes.forEach((e,i)=>e.style.setProperty("font-size",sizes[i]*scale+"px","important"));
 },{scale,dir});
 const trace=[];
 const sample=async(target,label)=>{
  await p.waitForTimeout(120);
  const r=await target.evaluate(async e=>{
   const b=e.getBoundingClientRect(),g=(await import("/ui.js")).elementPlacement(e),c=g?.clip;
   const l=Math.max(b.left,c?.left??0,0),r=Math.min(b.right,c?.right??innerWidth,innerWidth),t=Math.max(b.top,c?.top??0,0),d=Math.min(b.bottom,c?.bottom??innerHeight,innerHeight);
   const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),glyphs=[];let n;while(n=walker.nextNode())for(const m of n.data.matchAll(/\S/gu)){const q=new Range();q.setStart(n,m.index);q.setEnd(n,m.index+m[0].length);for(const b of q.getClientRects())if(b.width&&b.height)glyphs.push({left:b.left,right:b.right});}
   const label=e.matches("#nav button")?[...e.childNodes].find(n=>n.nodeType===Node.TEXT_NODE&&n.data.trim()):null;
   const lines=new Set();if(label)for(const m of label.data.matchAll(/\S/gu)){const q=new Range();q.setStart(label,m.index);q.setEnd(label,m.index+m[0].length);for(const g of q.getClientRects())if(g.width&&g.height)lines.add(Math.round(g.top));}
   return {id:e.id||e.dataset.view,text:e.innerText,wordLines:label?lines.size:null,focus:e===document.activeElement,keyboard:e.matches(":focus-visible"),rect:b.toJSON(),clip:c,
    hit:r>l&&d>t&&e.contains(document.elementFromPoint((l+r)/2,(t+d)/2)),aperture:[r-l,d-t],ink:glyphs.length>0&&glyphs.every(x=>x.left>=Math.max(0,b.left)-1&&x.right<=Math.min(innerWidth,b.right)+1),
    overflow:document.documentElement.scrollWidth-innerWidth};
  });trace.push({label,...r});return r;
 };
 const tabs=async(target,back=false)=>{
  for(let i=0;i<20&&!await target.evaluate(e=>e===document.activeElement);i++)await p.keyboard.press(back?"Shift+Tab":"Tab");
  assert.ok(await target.evaluate(e=>e===document.activeElement),"Native keyboard reaches "+await target.evaluate(e=>e.id||e.dataset.view));
 };
 const team=p.locator('#nav [data-view="team"]'),prefs=p.locator("#prefs"),work=p.locator("#workspace-work"),back=p.locator("#work-back"),chats=p.locator("#show-chats");
 // Only the starting landmark is explicitly focused; every subsequent
 // navigation and selection is an actual native keyboard operation.
 await p.locator(".mast .brand").focus();await tabs(team);await sample(team,"Team initial");
 await tabs(prefs);await sample(prefs,"Settings launch");await p.keyboard.press("Enter");await p.waitForSelector('#settings[data-ready="true"]');assert.match(await p.title(),/^Settings/);
 await sample(prefs,"Settings persistent");
 await tabs(work);await sample(work,"Work from Settings");await p.keyboard.press("Enter");await p.waitForSelector("#work-back:focus");assert.match(await p.title(),/^Work/);
 assert.equal(await back.innerText(),"Back to Settings");await sample(back,"Work Back");
 await p.keyboard.press("Enter");await p.waitForSelector("#workspace-work:focus");await p.waitForSelector('#settings[data-ready="true"]');await sample(work,"Settings return");
 await tabs(team,true);await sample(team,"Team launch");await p.keyboard.press("Enter");await board.locator(".team-card").first().waitFor();await sample(team,"Team return");
 await tabs(chats);await sample(chats,"Chats launch");await p.keyboard.press("Enter");await p.waitForSelector("#chat-rail:not([hidden])");
 await p.waitForSelector("#rail-search:focus");await sample(p.locator("#rail-search"),"Chats reader");
 await p.keyboard.press("Escape");await p.waitForSelector("#detail",{state:"hidden"});await sample(chats,"Chats exact return");
 console.log("PASS125_WORKSPACE_JOURNEY",JSON.stringify({width,height,scale,dir,trace}));
 for(const item of trace)assert.ok(item.focus&&item.keyboard&&item.hit&&item.aperture[0]>=20&&item.aperture[1]>=20&&item.overflow<=1&&(item.id==="rail-search"||item.ink)&&(item.wordLines===null||item.wordLines===1),JSON.stringify({width,height,scale,dir,item,trace}));
 assert.ok(!reads.includes("messages")&&!reads.includes("conversation"));assert.deepEqual(posts,[]);
});

