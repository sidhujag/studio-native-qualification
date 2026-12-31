
for(const [width,height] of [[820,340],[1180,340],[820,600],[1180,600],[568,300],[320,360]])
test("Team lane geometry · clear and restore last attention task at "+width+"x"+height,async t=>{
  const {p,board,cards,lane,move,refresh}=await teamReaderDesk(t,width,height);
  const original={...cards[1]},key=cards[1].key;
  const layout=()=>board.evaluate(el=>{
    const lanes=el.querySelector("#board-lanes"),style=getComputedStyle(lanes),att=lanes.querySelector('[data-lane="attention"]');
    const rows=[...lanes.querySelectorAll(":scope > [data-lane]")].map(item=>{
      const box=item.getBoundingClientRect();
      return {id:item.dataset.lane,x:box.x,w:box.width,h:box.height};
    });
    const stable=[...lanes.querySelectorAll('[data-lane="ready"] .team-card')].map(card=>{
      const r=card.getBoundingClientRect();return {key:card.dataset.taskKey,x:r.x,w:r.width,h:r.height};
    });
    const jump=att.querySelector(".ready-jump"),jumpBox=jump?.getBoundingClientRect();
    return {columns:style.gridTemplateColumns,container:style.containerName,display:style.display,
      rows,stable,attention:att.querySelectorAll(".team-card").length,empty:!!att.querySelector(".empty-lane"),
      itemsDisplay:getComputedStyle(att.querySelector(".lane-items")).display,jump:jumpBox?.width>0&&jumpBox?.height>0,
      active:document.activeElement.dataset.taskKey||document.activeElement.id,body:document.documentElement.scrollWidth};
  });
  const before=await layout();assert.equal(before.attention,1);assert.equal(before.active,key);
  move();await refresh();const empty=await layout();
  assert.equal(empty.attention,0);assert.ok(empty.empty);assert.equal(empty.active,key);
  // The exact current attention control stays available after the last task
  // moves, including in the narrow layout's deliberate compact empty lane.
  if(width<820){
    assert.ok(empty.jump);assert.equal(empty.itemsDisplay,"none");
    const jump=board.locator('[data-lane="attention"] .ready-jump');
    await jump.focus();await jump.press("Enter");
    assert.ok(await board.locator('[data-lane="ready"] .team-card').first().evaluate(e=>e===document.activeElement));
  }
  const working=lane("working"),attention=lane("attention");
  assert.equal(working.items.pop().key,key);working.count--;
  Object.assign(cards[1],original);attention.items.push(cards[1]);attention.count++;
  await refresh();const restored=await layout();
  console.log("TEAM_LANE_STABLE_GEOMETRY",JSON.stringify({width,height,before,empty,restored}));
  assert.equal(restored.attention,1);assert.ok(!restored.empty&&restored.itemsDisplay!=="none");
  assert.ok([before,empty,restored].every(r=>r.body<=width+1));
  const shape=r=>r.rows.map(({id,x,w})=>({id,x,w}));
  if(width>=820){
    assert.deepEqual(shape(empty),shape(before));assert.deepEqual(shape(restored),shape(before));
    assert.equal(empty.columns,before.columns);assert.equal(restored.columns,before.columns);
    assert.deepEqual(empty.stable,before.stable);assert.deepEqual(restored.stable,before.stable);
    if(height<=460)assert.equal(before.container,"lanes");
    else assert.notEqual(before.container,"lanes");
  }else{
    assert.deepEqual(restored.rows.map(r=>r.id),before.rows.map(r=>r.id));
    assert.equal(restored.jump,before.jump);
  }
});
