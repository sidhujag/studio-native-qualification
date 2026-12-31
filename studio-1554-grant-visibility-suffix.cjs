
for(const width of [320,1180])for(const state of ["active","paused"])
test("Standing permission · known expiry on visibility return before held workspace read "+state+" at "+width,async t=>{
 const {p,data,handlers,reads,posts}=await learningPage(t,width,"settings",board=>{
  const grant={id:3,action:"service_read",actor:"eng",team:false,members:["eng"],target:board.targets[0].target,
   status:state,revision:1,expires_at:now+8,day_limit:4,limit_micros:2000000,max_micros:500000,
   spent_micros:0,held_micros:5000,evidence:"Two checks",remedy:"Review the grant",available:true};
  board.grants=[grant,{...grant,id:4,status:"active",expires_at:now+120}];
 });
 const row=p.locator('#permissions [data-standing-permission-id="3"]'),other=p.locator('#permissions [data-standing-permission-id="4"]');
 const summary=row.locator(":scope > summary"),control=row.getByRole("button",{name:/^Revoke permission #3/});
 await summary.press("Enter");assert.match(await summary.locator("small").textContent(),new RegExp("^"+state));
 assert.ok(await control.isEnabled());
 const newer=state==="paused";
 if(newer){await p.locator('#service-permission > summary').press("Enter");await p.locator('#service-permission input[name=evidence]').fill("Keep separate owner draft");}
 else{await control.focus();await control.evaluate(el=>el.scrollIntoView({block:"center",behavior:"instant"}));}
 const owned=newer?p.locator('#service-permission input[name=evidence]'):control;
 const old=await owned.elementHandle();assert.ok(await old.evaluate(el=>el===document.activeElement));
 const snapshot=handlers.snapshot,held=Promise.withResolvers(),started=Promise.withResolvers();
 t.after(()=>held.resolve());handlers.snapshot=async()=>{started.resolve();await held.promise;return {...snapshot(),now:now+8};};
 const count=reads.length,stamp=await p.textContent("#sync"),learningReads=reads.filter(op=>op==="learning").length;
 await p.evaluate(()=>{Object.defineProperty(document,"hidden",{value:true,configurable:true});document.dispatchEvent(new Event("visibilitychange"));});
 await p.clock.fastForward(8000);
 assert.equal(reads.slice(count).filter(op=>op==="snapshot").length,0);
 await p.evaluate(()=>{Object.defineProperty(document,"hidden",{value:false,configurable:true});document.dispatchEvent(new Event("visibilitychange"));});
 await started.promise;
 const actual=await row.evaluate(el=>({status:el.querySelector("summary small").textContent,controls:[...el.querySelectorAll("button.learn-change")].map(b=>({disabled:b.disabled,label:b.ariaLabel})),
   focus:document.activeElement.name||document.activeElement.parentElement?.dataset.standingPermissionId,
   draft:document.querySelector('#service-permission input[name=evidence]').value}));
 console.log("GRANT_VISIBILITY_DEADLINE",JSON.stringify({width,state,newer,actual}));
 assert.equal(await p.textContent("#sync"),stamp);assert.equal(reads.filter(op=>op==="learning").length,learningReads);assert.deepEqual(posts,[]);
 assert.match(await other.locator("summary small").textContent(),/^active/);
 if(newer){assert.equal(actual.focus,"evidence");assert.equal(actual.draft,"Keep separate owner draft");assert.ok(await old.evaluate(el=>el.isConnected&&el===document.activeElement));}
 assert.match(actual.status,/^expired/,"Known permission must expire on visible return before another workspace snapshot.");
 assert.deepEqual(actual.controls,[]);if(!newer)assert.equal(actual.focus,"3");
 held.resolve();await p.waitForFunction(prior=>document.getElementById("sync").textContent!==prior,stamp);
 assert.match(await summary.locator("small").textContent(),/^expired/);assert.equal(await row.locator("button.learn-change").count(),0);
 assert.deepEqual(posts,[]);
});
