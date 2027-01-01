
for(const width of [320,1180])for(const mode of ["reader review title","review passive count","close passive count"])
test("Profile standing · independent exact selected source "+width+" "+mode,async t=>{
 const {p,user,handlers,start,reads,posts}=await chatDesk(t,width,{wheel:true});
 user.standing=true;
 handlers.snapshot().members.find(m=>m.id==="eng").independent=true;
 const latest={key:"peer:31",title:"Fictional reviewed work",outcome:"approved",reviewer:"coordinator",at:now-245};
 let summary={work:{approved:1,contributions:2,checked:1,used:1,latest}},asOf=now;
 handlers["member-standing"]=member=>({member,as_of:asOf,...summary});
 await start();await p.click("#rail-dms [data-thread='dm:eng']");
 await p.fill("#draft","Keep this fictional draft");
 await p.locator("#profile-toggle").press("Enter");
 const panel=p.locator("#profile-standing"),reader=p.locator("#person-more");
 const review=panel.locator("button[data-key='peer:31']"),count=panel.getByText("1 approved",{exact:true});
 await count.waitFor();await review.waitFor();
 const source=mode==="reader review title"?review.locator("bdi").first():count;
 const active=mode==="reader review title"?reader:mode==="review passive count"?review:p.locator("#side-close");
 await active.focus();
 await source.evaluate(el=>el.scrollIntoView({block:"center",behavior:"instant"}));
 const before=await source.evaluate((el,mode)=>{
   const n=el.firstChild,s=getSelection(),from=2,to=n.length,r=new Range();
   r.setStart(n,from);r.setEnd(n,from+1);const g=r.getBoundingClientRect();
   const hit=g.width>0&&g.height>0&&el.contains(document.elementFromPoint(g.x+g.width/2,g.y+g.height/2));
   s.setBaseAndExtent(n,to,n,from);
   window.independentStanding={n,anchor:s.anchorNode,focus:s.focusNode,a:s.anchorOffset,b:s.focusOffset,
     active:document.activeElement,review:document.querySelector("#profile-standing button[data-key]")};
   return {text:s.toString(),exact:s.anchorNode===n&&s.focusNode===n&&s.anchorOffset===to&&s.focusOffset===from,
     active:document.activeElement.id||document.activeElement.dataset.key,hit,select:getComputedStyle(el).userSelect};
 },mode);
 const expectedFocus=mode==="reader review title"?"person-more":mode==="review passive count"?"peer:31":"side-close";
 assert.ok(before.exact&&before.text&&before.hit&&before.active===expectedFocus,JSON.stringify(before));
 const held=Promise.withResolvers(),entered=Promise.withResolvers(),original=handlers["member-standing"];t.after(()=>held.resolve(original("eng")));
 handlers["member-standing"]=member=>{entered.resolve(member);return held.promise;};
 const n=reads.filter(op=>op==="member-standing").length,tick=p.clock.fastForward(13000);assert.equal(await entered.promise,"eng");
 summary={work:{...summary.work,contributions:3}};
 if(mode==="reader review title")asOf+=120;
 if(mode==="review passive count")summary.work.latest={...latest,title:"Updated fictional reviewed work"};
 handlers["member-standing"]=original;held.resolve(original("eng"));await tick;
 await panel.getByText("3 contributions · 1 checked and 1 used by other operators",{exact:true}).waitFor();
 if(mode==="review passive count")assert.equal(await review.locator("bdi").first().textContent(),"Updated fictional reviewed work");
 if(mode==="reader review title")assert.match(await review.locator("time").textContent(),/6m ago/);
 const after=await panel.evaluate(el=>{
   const h=independentStanding,s=getSelection();
   return {text:s.toString(),exact:s.anchorNode===h.anchor&&s.focusNode===h.focus&&s.anchorOffset===h.a&&s.focusOffset===h.b,
     attached:h.n.isConnected,active:document.activeElement.id||document.activeElement.dataset.key,
     originalFocus:document.activeElement===h.active,reviewSame:el.querySelector("button[data-key]")===h.review};
 });
 console.log("PROFILE_STANDING_INDEPENDENT_SELECTION",JSON.stringify({width,mode,before,after}));
 assert.ok(after.attached&&after.exact&&after.text===before.text&&after.active===expectedFocus,JSON.stringify({before,after}));
 if(mode!=="close passive count")assert.equal(after.reviewSame,mode==="reader review title");
 assert.equal(await p.locator("#draft").inputValue(),"Keep this fictional draft");
 assert.equal(reads.filter(op=>op==="member-standing").length,n+1);assert.deepEqual(posts,[]);assert.ok(await reader.isVisible());
});
