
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

for(const width of [820,1180])for(const dir of ["ltr","rtl"])
test("Team initials bounds · 2× actual fallback glyphs and owner scroll at "+width+" "+dir,async t=>{
  const {p,board,cards,members,ready,posts}=await boardDesk(t,width);
  Object.assign(members[3],{name:"王明",portrait:""});
  Object.assign(members[5],{name:"李华",portrait:""});
  Object.assign(cards[1],{assignees:["dev-2","com1"],assignee_count:2});
  await p.setViewportSize({width,height:760});await ready();
  await p.evaluate(d=>{document.documentElement.dir=d;},dir);
  const owner=board.locator('[data-lane="attention"] .team-owner');
  await owner.evaluate(e=>{e.style.fontSize="26px";for(const a of e.querySelectorAll(".avatar"))a.style.fontSize="20px";});
  const state=await owner.evaluate(e=>{
    const box=r=>r.getBoundingClientRect(),r=box(e),face=e.querySelector(".team-faces"),f=box(face),name=box(e.querySelector("b"));
    const marks=[...face.querySelectorAll(".team-face-mark")].map(mark=>{
      const avatar=mark.closest(".avatar"),a=box(avatar),m=box(mark);
      const range=new Range();range.selectNodeContents(mark);
      const glyph=range.getBoundingClientRect(),clipped=glyph.left<m.left-.5||glyph.right>m.right+.5;
      return {text:mark.textContent,rect:m.toJSON(),avatar:a.toJSON(),glyph:glyph.toJSON(),glyphInside:!clipped&&glyph.left>=a.left-.5&&glyph.right<=a.right+.5&&glyph.width>0&&glyph.height>0,ownScroll:avatar.scrollWidth-avatar.clientWidth,markScroll:mark.scrollWidth-mark.clientWidth,clearName:a.right<=name.left+.5||a.left>=name.right-.5||a.bottom<=name.top+.5||a.top>=name.bottom-.5};
    });
    return {font:parseFloat(getComputedStyle(e).fontSize),faces:f.toJSON(),owner:r.toJSON(),marks,ownerScroll:e.scrollWidth-e.clientWidth,facesScroll:face.scrollWidth-face.clientWidth,bodyScroll:document.documentElement.scrollWidth-innerWidth};
  });
  console.log("TEAM_INITIALS_BOUNDS",JSON.stringify({width,dir,state}));
  assert.equal(state.font,26);assert.deepEqual(state.marks.map(m=>m.text),["王明","李华"]);
  assert.ok(state.marks.every(m=>m.glyphInside&&m.clearName&&m.ownScroll<=1&&m.markScroll<=1),JSON.stringify(state));
  assert.ok(state.ownerScroll<=1&&state.facesScroll<=1&&state.bodyScroll<=1,JSON.stringify(state));
  assert.ok(posts.every(post=>post.op==="apps"));
});

test("Team lane headings · hidden midnight exact current focus geometry",async t=>{
 const width=1180,height=340,{p,board,lane,time,screen,hold}=await teamReaderDesk(t,width,height);
 const geometry=()=>board.evaluate(e=>{const lanes=e.querySelector("#board-lanes"),rect=x=>x.getBoundingClientRect().toJSON();return {board:rect(e),lanes:rect(lanes),rows:getComputedStyle(lanes).gridTemplateRows,children:[...lanes.querySelectorAll(":scope>.team-lane")].map(l=>({id:l.dataset.lane,rect:rect(l),heading:rect(l.querySelector(".lane-heading")),title:rect(l.querySelector(".lane-title")),text:l.querySelector(".lane-heading").innerText,items:rect(l.querySelector(".lane-items"))}))};});
 const hidden=value=>p.evaluate(value=>{Object.defineProperty(document,"hidden",{get:()=>value,configurable:true});document.dispatchEvent(new Event("visibilitychange"));},value);
 const before=await screen(),old=await geometry();
 await hidden(true);time(now+86400);Object.assign(lane("done"),{items:[],count:0});
 const release=await hold(()=>hidden(false));
 const waiting=await screen(),pending=await geometry(),done=await board.locator('[data-lane="done"] .team-card').count();
 await release();const after=await screen(),final=await geometry();
 console.log("TEAM_MIDNIGHT_GEOMETRY",JSON.stringify({before,old,waiting,pending,after,final}));
 assert.equal(done,0);
 for(const state of [waiting,after]){assert.equal(state.focus,"peer:32");assert.ok(Math.abs(before.top-state.top)<1,JSON.stringify({before,state}));}
});
