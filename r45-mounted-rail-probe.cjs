
// Independent test-only mounted state probe; original production tree unchanged.
test("Agent0 initialized linked task cannot retain task provenance with rail disabled",async t=>{
  const {p,posts,handlers}=await linkedTaskThread(t,320,650,true);
  const draft=p.locator("#discussion-draft");
  await draft.fill("Keep exact draft");
  await p.locator("#detail,#detail *").evaluateAll(nodes=>{
    const sizes=nodes.map(el=>parseFloat(getComputedStyle(el).fontSize));
    nodes.forEach((el,i)=>{el.style.fontSize=3*sizes[i]+"px";el.style.fontFamily="monospace";});
  });
  await p.setViewportSize({width:320,height:180});
  await p.waitForSelector("#detail[data-team-task] #rail-toggle:visible");
  await draft.focus();
  await p.keyboard.press("Tab");
  await p.waitForSelector("#discussion-send:focus");
  await composerTarget(p,"#discussion-send");
  await composerTarget(p,"#rail-toggle");
  await composerTarget(p,"#close");
  assert.equal(await draft.inputValue(),"Keep exact draft");
  const actual=()=>p.evaluate(()=>({rail:!document.querySelector("#rail-toggle").hidden,
    teamTask:document.querySelector("#detail").hasAttribute("data-team-task"),
    detail:document.querySelector("#detail").open,
    reader:document.querySelector(".discussion-list")?.getBoundingClientRect().height,
    reply:document.querySelector("#discussion-send")?.getBoundingClientRect().height}));
  const before=await actual();
  assert.equal(before.rail,true);assert.equal(before.teamTask,true);
  handlers.session().conversations=false;
  await p.clock.fastForward(5200);
  await p.waitForFunction(()=>!document.querySelector("#detail").hasAttribute("data-team-task")&&document.querySelector("#rail-toggle").hidden);
  const after=await actual();
  assert.equal(after.rail,false);assert.equal(after.teamTask,false);
  console.log("AGENT0_MOUNTED_RAIL_AUTHORITY",JSON.stringify({before,after}));
  assert.deepEqual(posts,[]);
});
