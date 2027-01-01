
// Qualification-only accepted synthetic roster projection change; no write or provider.
for(const width of [320,1180])test("Passive hierarchy exact portrait contact and reparented task "+width,async t=>{
 const {p,open,user,handlers,reads,posts}=await chatDesk(t,width),members=handlers.snapshot().members;
 user.team_board=true;
 const lead=members.find(m=>m.id==="eng"),child=members.find(m=>m.id==="dev-1");
 lead.portrait="p01";
 const sibling={id:"parallel-lead",manager_id:"coordinator",sector:lead.sector,name:"Other fictional lead",role:lead.role,independent:true};
 const report={id:"parallel-report",manager_id:sibling.id,sector:lead.sector,name:"Fictional report",role:"Contributor",independent:true};
 const stable={id:"unaffected-lead",manager_id:"coordinator",sector:"studio",name:"Unchanged fictional lead",role:"Lead",independent:true};
 members.push(sibling,report,stable);
 await open();await p.locator("#team-hierarchy").press("Enter");assert.equal(await p.locator("#team-hierarchy").getAttribute("aria-pressed"),"true");const member=id=>p.locator('#branches [data-member="'+id+'"]'),branch=id=>member(id).locator("xpath=ancestor::div[contains(@class,'report-branch')][1]");
 const disclosure=id=>p.locator('#branches [data-report-branch="'+id+'"]'),task=p.locator('#branches [data-task-key="peer:31"]');
 await member(lead.id).waitFor();await task.waitFor();assert.equal(await member(lead.id).locator(".avatar").getAttribute("data-portrait"),"p01");
 const priorName=await task.getAttribute("aria-label"),priorLead=await branch(lead.id).elementHandle(),priorSibling=await branch(sibling.id).elementHandle(),priorStable=await branch(stable.id).elementHandle();
 for(const id of [lead.id,sibling.id])if(!await disclosure(id).evaluate(e=>e.parentElement.open))await disclosure(id).press("Enter");await p.clock.runFor(100);
 await member(child.id).waitFor({state:"attached"});await member(report.id).waitFor({state:"attached"});
 await member(stable.id).focus();const oldStable=await member(stable.id).elementHandle();
 const poll=async mutate=>{const count=reads.length,stamp=await p.textContent("#sync");mutate();await p.clock.fastForward(5200);await p.waitForFunction(t=>document.getElementById("sync").textContent!==t,stamp);assert.deepEqual(reads.slice(count),["session","snapshot"]);};
 await poll(()=>{lead.portrait="p02";sibling.name=lead.name+"\u2800";});
 await p.waitForSelector('#branches [data-member="eng"] .avatar[data-portrait="p02"]');
 const nextName=await task.getAttribute("aria-label"),leadLabel=await disclosure(lead.id).getAttribute("aria-label"),siblingLabel=await disclosure(sibling.id).getAttribute("aria-label");
 assert.notEqual(nextName,priorName);assert.ok(nextName.includes(lead.id));assert.notEqual(leadLabel,siblingLabel);assert.ok(leadLabel.includes(lead.id)&&siblingLabel.includes(sibling.id));
 assert.equal(await priorLead.evaluate(e=>e.isConnected),false);assert.equal(await priorSibling.evaluate(e=>e.isConnected),false);
 assert.ok(await priorStable.evaluate(e=>e.isConnected)&&await oldStable.evaluate(e=>e===document.activeElement));
 assert.ok(await disclosure(lead.id).evaluate(e=>e.parentElement.open));assert.ok(await disclosure(sibling.id).evaluate(e=>e.parentElement.open));
 const nextLead=await branch(lead.id).elementHandle(),nextSibling=await branch(sibling.id).elementHandle();
 await poll(()=>{});assert.ok(await nextLead.evaluate(e=>e.isConnected)&&await nextSibling.evaluate(e=>e.isConnected));
 await poll(()=>{child.manager_id=sibling.id;});
 await p.waitForFunction(id=>document.querySelector('#branches > .report-branch [data-report-branch="parallel-lead"]')?.parentElement.querySelector('[data-member="'+id+'"]'),child.id);
 assert.equal(await member(child.id).count(),1);assert.equal(await disclosure(lead.id).count(),0);
 assert.equal(await disclosure(sibling.id).innerText(),"2 direct reports");assert.ok(await disclosure(sibling.id).evaluate(e=>e.parentElement.open));
 assert.equal(await nextLead.evaluate(e=>e.isConnected),false);assert.equal(await nextSibling.evaluate(e=>e.isConnected),false);
 assert.ok(await priorStable.evaluate(e=>e.isConnected)&&await oldStable.evaluate(e=>e===document.activeElement));
 await task.focus();await task.press("Enter");await p.waitForSelector("#team-task .task-title:has-text('Check the wallet upgrade')");
 assert.ok(!reads.includes("messages")&&!reads.includes("conversation"));assert.deepEqual(posts,[]);
 console.log("HIERARCHY_EXACT_PROJECTION",JSON.stringify({width,priorName,nextName,leadLabel,siblingLabel,portrait:"p02",child:child.id}));
});
