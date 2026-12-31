
// A recent activity prepend changes row positions while a keyboard reader
// is parked farther down. No row is activated or conversation opened.
for(const [width,scale,dir] of [[320,1,"ltr"],[390,2,"rtl"]])for(const role of ["owner","viewer"])test("Recent activity settled native prepend "+[role,width,scale,dir].join(" "),async t=>{
 const {p,open,handlers,posts,reads}=await portal(t,{role,width,wheel:true}),snapshot=handlers.snapshot();
 snapshot.activity=Array.from({length:28},(_,i)=>({id:500+i,member_id:i%2?"eng":"dev-1",kind:"work",at:now-i-10}));
 snapshot.projects=[];snapshot.cases=[];handlers.snapshot=()=>snapshot;
 await pauseBeforeOpen(p,2);await p.setViewportSize({width,height:340});await open("/#activity");
 await p.locator('#timeline [data-shared-row="event:527"]').waitFor({state:"attached"});
 await p.evaluate(dir=>document.documentElement.dir=dir,dir);
 // Use a stylesheet for dynamically rebuilt rows, not test-only old inline geometry.
 if(scale!==1)await p.evaluate(scale=>{const root=document.getElementById("shared-activity"),sample=root.querySelector(".lineitem"),copy=sample.querySelector(".copy"),strong=copy.querySelector("strong"),small=copy.querySelector("small"),age=sample.querySelector(":scope>small"),avatar=sample.querySelector(".avatar");const sheet=[...document.styleSheets].find(s=>s.href?.endsWith("/style.css")),rules=[["#shared-activity",root],["#shared-activity .lineitem",sample],["#shared-activity .copy",copy],["#shared-activity .copy strong",strong],["#shared-activity .copy small",small],["#shared-activity .lineitem>small",age],["#shared-activity .avatar",avatar]];const sizes=rules.map(([selector,e])=>[selector,parseFloat(getComputedStyle(e).fontSize)]);for(const [selector,size] of sizes)sheet.insertRule(selector+"{font-size:"+size*scale+"px!important}",sheet.cssRules.length);},scale);
 const focused=p.locator('#timeline [data-shared-row="event:502"]');
 await focused.evaluate(e=>{e.scrollIntoView({block:"center",behavior:"instant"});e.focus({preventScroll:true});});
 const geo=el=>el.evaluate(e=>{const r=e.getBoundingClientRect();return {focus:e===document.activeElement,top:r.top,bottom:r.bottom,y:scrollY,full:r.top>=0&&r.bottom<=innerHeight,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)),w:r.width,h:r.height};});
 const initial=await geo(focused);assert.ok(initial.focus&&initial.full&&initial.hit,JSON.stringify(initial));
 const box=await focused.boundingBox();await p.mouse.move(box.x+box.width/2,box.y+box.height/2);
 const target=await p.evaluate(()=>Math.min(scrollY+620,document.scrollingElement.scrollHeight-innerHeight));
 await p.evaluate(({target,initial})=>{
   window.recentActivityWheel={wheel:[],end:[],scroll:[]};
   window.addEventListener("wheel",e=>{if(e.isTrusted&&e.deltaY===620)recentActivityWheel.wheel.push([e.deltaY,scrollY]);},{capture:true,passive:true});
   document.addEventListener("scroll",e=>{if(e.isTrusted&&e.target===document)recentActivityWheel.scroll.push(scrollY);},{capture:true,passive:true});
   document.addEventListener("scrollend",e=>{if(e.isTrusted&&e.target===document&&recentActivityWheel.wheel.length&&scrollY>initial&&Math.abs(scrollY-target)<=1)recentActivityWheel.end.push(scrollY);},{capture:true,passive:true});
 },{target,initial:initial.y});
 await p.mouse.wheel(0,620);await p.waitForFunction(y=>Math.abs(scrollY-y)<=1&&recentActivityWheel.end.at(-1)===scrollY,target);await p.clock.runFor(64);
 const nativeEnd=await p.evaluate(()=>({y:scrollY,...recentActivityWheel}));assert.ok(nativeEnd.wheel.length&&nativeEnd.end.at(-1)===nativeEnd.y,JSON.stringify(nativeEnd));
 const parked=await geo(focused);assert.ok(parked.focus&&parked.bottom<=0);
 const point=await p.evaluate(()=>{for(const e of document.querySelectorAll("#timeline [data-shared-row]")){const r=e.getBoundingClientRect();if(r.top>=0&&r.bottom<=innerHeight&&e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)))return {key:e.dataset.sharedRow,top:r.top};}});
 assert.ok(point);const marker=p.locator('#timeline [data-shared-row="'+point.key+'"]'),count=reads.filter(op=>op==="snapshot").length;
 snapshot.activity.unshift({id:900,member_id:"eng",kind:"progress",at:now});
 await passiveReadingPulse(p);await p.locator('#timeline [data-shared-row="event:900"]').waitFor({state:"attached"});
 const after=await geo(focused),visible=await geo(marker);
 console.log("RECENT_ACTIVITY_SETTLED_PREPEND",JSON.stringify({role,width,scale,dir,initial,parked,point,after,visible,nativeEnd,finalTrace:await p.evaluate(()=>recentActivityWheel)}));
 assert.ok(after.focus&&after.bottom<=0&&visible.full&&visible.hit&&Math.abs(visible.top-point.top)<=1,JSON.stringify({after,visible,point}));
 assert.equal(reads.filter(op=>op==="snapshot").length,count+1);assert.deepEqual(posts,[]);assert.ok(!reads.includes("messages")&&!reads.includes("conversation"));
});
