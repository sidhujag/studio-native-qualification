
for(const dir of ["ltr","rtl"])for(const entry of ["first short","resize"])test("Agent0 mounted plain reference whole-line aperture "+dir+" "+entry,async t=>{
 const {p,panel,directory,find,pick,button,state,calls}=await mount(t,568,400,false,false,15000);
 state.knowledgeDetails={"report:7":{body:"Fictional plain reference. Compare the report. שלום 42! مرحبا 27! Review each line. Review the matching summary.".repeat(4)}};
 await directory();await find();const row=pick("The first release");await row.waitFor();
 await p.evaluate(dir=>{
  document.documentElement.dir=dir;
  const sheet=[...document.styleSheets].find(s=>s.href?.endsWith("/apps.css"));
  for(const rule of [".ap-panel .ap-reading{font-size:45px!important}",".ap-panel .ap-btn{font-size:42px!important}",".ap-panel .ap-top h2{font-size:51px!important}"])
    sheet.insertRule(rule,sheet.cssRules.length);
 },dir);
 if(entry==="first short")await p.setViewportSize({width:568,height:180});
 await row.press("Enter");const reader=panel.getByRole("region",{name:"The first release",exact:true}),reading=panel.locator(".ap-reading");
 await reading.waitFor();await reader.waitFor();
 const close=button("Close Apps"),footer=button("Open in Knowledge");
 const settle=()=>p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
 const sample=()=>reader.evaluate(e=>{const r=e.getBoundingClientRect(),d=e.closest("dialog").getBoundingClientRect(),text=e.querySelector(".ap-reading"),line=parseFloat(getComputedStyle(text).lineHeight);
  return {active:e===document.activeElement,tab:e.tabIndex,bar:e.contains(e.closest(".ap-panel").querySelector(".ap-bar")),height:e.clientHeight,
    aperture:Math.min(innerHeight,r.bottom,d.bottom)-Math.max(0,r.top,d.top),line,y:e.scrollTop,max:e.scrollHeight-e.clientHeight,spill:e.scrollWidth-e.clientWidth};});
 await settle();await settle();await close.focus();await p.keyboard.press("Tab");await settle();
 const initial=await sample();assert.ok(initial.active&&initial.tab===0&&initial.max>0&&initial.spill<=1,JSON.stringify(initial));
 if(entry==="resize"){
  await p.keyboard.press("PageDown");await p.waitForFunction(()=>document.querySelector(".ap-scroll").scrollTop>0);await settle();
  const parked=await sample();await p.setViewportSize({width:568,height:180});await settle();await settle();
  const shrunk=await sample();assert.ok(shrunk.active&&shrunk.y===parked.y,JSON.stringify({parked,shrunk}));
 }
 await settle();const short=await sample();console.log("MOUNTED_REFERENCE_SHORT",JSON.stringify({dir,entry,initial,short}));
 assert.ok(short.active&&short.bar&&short.aperture>=Math.ceil(short.line)&&short.spill<=1,JSON.stringify(short));
 await p.keyboard.press("End");await p.waitForFunction(()=>{let e=document.querySelector(".ap-scroll");return e.scrollHeight-e.clientHeight-e.scrollTop<=1});await settle();
 assert.ok((await sample()).active);await p.keyboard.press("Tab");await settle();
 assert.ok(await footer.evaluate(e=>{const r=e.getBoundingClientRect();return e===document.activeElement&&e.matches(":focus-visible")&&e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}));
 await p.keyboard.press("Shift+Tab");assert.ok((await sample()).active);
 await p.keyboard.press("Home");await p.waitForFunction(()=>document.querySelector(".ap-scroll").scrollTop===0);await settle();
 await p.keyboard.press("PageDown");await p.waitForFunction(()=>document.querySelector(".ap-scroll").scrollTop>0);await settle();
 const parked=await sample();await p.setViewportSize({width:568,height:400});await settle();await settle();
 const grown=await sample();assert.ok(grown.active&&grown.height>=Math.ceil(grown.line)&&grown.y===Math.min(parked.y,grown.max)&&grown.spill<=1,JSON.stringify({parked,grown}));
 await settle();assert.deepEqual(await sample(),grown);
 assert.deepEqual(calls.filter(c=>c.action==="knowledge").map(c=>c.key),["report:7"]);assert.ok(calls.every(c=>["catalog","discover","knowledge"].includes(c.action)));
 await button("Back").press("Enter");await row.waitFor();assert.equal(await panel.locator(".ap-scroll").getAttribute("role"),null);assert.equal(await panel.locator(".ap-scroll").getAttribute("aria-label"),null);
});
