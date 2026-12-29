test("Agent0 diagnostic · delayed chat replacement requires explicit discard before newer exact read",async t=>{
  const older="chat",change="replacement";
  const {p,dm,card,history,channel,requests,writes}=await mount(t,{width:1180,height:760});
  signedPrivateCard(card,history);card.sent=false;delete card.actions[0].inputSchema.properties.build.enum;
  await dm();await p.fill("#draft","Separate chat draft");
  const row=p.locator('#messages [data-message="39"]'),panel=p.locator(".apps-host"),chat=older==="chat";
  const open=()=>button(row,"Open").click(),source=chat?panel:row;
  if(chat){await open();await button(panel,"Choose build").waitFor();}
  // Snapshot the old question before changing either source. A separate
  // gate prevents a later access check from masking a transient rollback.
  const old=structuredClone(card),page=structuredClone(history);
  page.at(-2).body="Earlier chat update";
  const first=Promise.withResolvers(),later=Promise.withResolvers();
  t.after(()=>{first.resolve();later.resolve();});
  const match=r=>chat?r.url().includes("op=messages"):r.url().endsWith("?op=apps")&&r.postDataJSON().action==="shared";
  let seen=false,queuedPage=page;const queued=[];
  await p.route(chat?"**/api/studio?op=messages*":"**/api/studio?op=apps",async route=>{
    if(!match(route.request()))return route.fallback();
    if(seen){
      queued.push(route.request());await later.promise;
      // Hold earlier chat reads to the confirmed replacement, even after the
      // test explicitly changes the authority for its next Apps read.
      return route.fulfill({json:{member:"eng",items:queuedPage,media_previews:true}});
    }
    seen=true;await first.promise;
    if(change==="503")return route.fulfill({status:503,json:{error:"Unavailable"}});
    return route.fulfill({json:chat?{member:"eng",items:page,media_previews:true}:{items:change==="empty"?[]:[old],next:null}});
  });
  const pending=p.waitForRequest(match);
  if(chat)await p.clock.fastForward(6600);else await open();
  const request=await pending;
  if(change==="other page")history.pop();
  else if(change==="withdrawal"){card.actions=[];card.can_respond=false;}
  else{
    if(change!=="same stamp")card.stamp="replacement-question";
    card.actions[0].label="Publish replacement";
  }
  if(chat)await open();
  else{
    history[37].body="Current chat update";
    if(change!=="other page")channel.app_revision++;
    await p.clock.fastForward(6600);
    await p.locator('#messages [data-message="38"]').getByText("Current chat update",{exact:true}).waitFor();
  }
  const field=source.getByLabel("Build",{exact:true}),answer="Keep the confirmed "+(chat?"Apps":"chat")+" answer";
  if(change==="withdrawal")await source.getByText("Read-only",{exact:true}).waitFor();
  else if(change!=="other page"){
    await button(source,"Publish replacement").click();await field.fill(answer);
  }
  first.resolve();await (await request.response()).finished();
  await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
  if(change==="other page"){
    // Omitting the entire post cannot withdraw a valid detail read.
    await button(panel,"Choose build").waitFor();
  }else{
    for(const scope of [row,panel])assert.equal(await button(scope,"Choose build").count(),0);
    if(chat)assert.equal(await (change==="withdrawal"?row.getByText("Read-only",{exact:true}):button(row,"Publish replacement")).count(),1);
    if(change==="withdrawal")assert.equal(await source.getByText("Read-only",{exact:true}).count(),1);
    else{
      assert.equal(await field.count(),1);assert.equal(await field.inputValue(),answer);
      assert.ok(await field.isEditable());assert.equal(await button(source,"Publish replacement").count(),1);
    }
  }
  queuedPage=structuredClone(history);
  later.resolve();
  for(const r of queued)await (await r.response()).finished();
  // The previous response still shows a valid unsent replacement. A fresh
  // open is now an explicit navigation action, not a passive read.
  assert.equal(await field.inputValue(),answer);
  assert.ok(await field.isEditable());
  assert.equal(await button(panel,"Publish replacement").count(),1);
  const dialogs=[],fresh=[];
  let allow=false;
  function exactShared(req){
    if(!req.url().endsWith("?op=apps"))return false;
    const body=req.postDataJSON();
    return body?.action==="shared"&&body.destination?.thread===old.destination.thread&&
      body.destination?.root===old.destination.root&&Array.isArray(body.events)&&body.events.includes(old.event);
  }
  p.on("request",req=>{if(exactShared(req))fresh.push(req.postDataJSON());});
  p.on("dialog",d=>{dialogs.push(d.message());return allow?d.accept():d.dismiss();});
  Object.assign(card,old);
  await open();
  assert.deepEqual(dialogs,["Discard unsent private responses?"]);
  assert.deepEqual(fresh,[],"Declining navigation cannot initiate a newer exact shared request");
  assert.equal(await field.inputValue(),answer);
  assert.ok(await field.isEditable());
  assert.equal(await button(panel,"Choose build").count(),0);
  allow=true;
  const newest=p.waitForRequest(exactShared);
  await open();
  const freshRequest=await newest,response=await freshRequest.response();
  assert.equal(response.status(),200);
  const returned=(await response.json()).items.find(item=>item.event===old.event&&
    item.destination.thread===old.destination.thread&&item.destination.root===old.destination.root);
  assert.deepEqual(returned,JSON.parse(JSON.stringify(old)),"The newly dispatched exact read actually returned the original wire question");
  await button(panel,"Choose build").waitFor();
  await button(row,"Choose build").waitFor();
  assert.equal(await field.count(),0);
  assert.deepEqual(dialogs,["Discard unsent private responses?","Discard unsent private responses?"]);
  console.log("EXACT_NEW_SHARED",JSON.stringify({dialogs,request:freshRequest.postDataJSON(),stamp:returned.stamp,action:returned.actions[0].label,fresh: fresh.length,queued:queued.length}));
  assert.equal(await p.inputValue("#draft"),"Separate chat draft");assert.deepEqual(writes,[]);
  assert.ok(!requests.some(r=>["respond","vote","call","share"].includes(r.action)));
});
