
for(const width of [320,1180])for(const dir of ["ltr","rtl"])test("Mounted modal Inbox · exact logical caption start "+width+" "+dir,async t=>{
  const {p,open,handlers,reads,posts}=await inboxFixture(t,width);
  handlers.inbox=()=>({unread:0,latest:[]});
  const snapshot=handlers.snapshot(),eng=snapshot.members.find(m=>m.id==="eng"),dev=snapshot.members.find(m=>m.id==="dev-1");
  assert.ok(eng&&dev);eng.name="Fictional reader";dev.name="قارئ تجريبي";
  const group="Review the latest community workshop · قناة تجريبية · release guide";
  assert.ok([...group].length<=72);
  const latest=[{thread:"dm:eng",id:101,sender:"eng",count:9,kind:"dm"},
    {thread:"group:7",id:100,sender:"dev-1",title:group,count:2,kind:"reply"},
    {thread:"decision:13",id:99,sender:"eng",title:"Review · قناة تجريبية",count:1,kind:"decision"}];
  handlers.inbox=()=>({unread:12,latest});
  await open("/#activity");await p.click("#open-inbox");
  const dialog=p.locator("#chat-inbox"),rows=dialog.locator("#inbox-items>.lineitem");
  await rows.nth(2).waitFor();assert.equal(await rows.count(),3);
  await dialog.evaluate((e,dir)=>{e.dir=dir;const els=[...e.querySelectorAll("#inbox-items,#inbox-items *")],sizes=els.map(el=>parseFloat(getComputedStyle(el).fontSize));els.forEach((el,i)=>el.style.fontSize=sizes[i]*2+"px");},dir);
  const all=[];
  for(let i=0;i<3;i++){
    const row=rows.nth(i);await row.evaluate(e=>{e.focus({preventScroll:true});e.scrollIntoView({block:"start",behavior:"instant"});});
    const got=await row.evaluate(e=>{
      const copy=e.querySelector(".copy").getBoundingClientRect(),badge=e.querySelector(".count"),br=badge?.getBoundingClientRect();
      const labels=[...e.querySelectorAll(".copy>*")].map(label=>{
        const box=label.getBoundingClientRect(),range=new Range();range.selectNodeContents(label);const rects=[...range.getClientRects()].filter(r=>r.width>0&&r.height>0);
        const direction=getComputedStyle(label).direction;
        return {text:label.textContent,start:Math.min(...rects.map(r=>direction==="rtl"?box.right-r.right:r.left-box.left)),
          contained:rects.every(r=>r.left>=box.left-.5&&r.right<=box.right+.5),
          hit:rects.some(r=>label.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)))};
      });
      return {thread:e.dataset.thread,dir:getComputedStyle(e).direction,focus:e===document.activeElement,
        count:badge?.textContent||"",badgeSide:!br|| (getComputedStyle(e).direction==="rtl"?br.right<=copy.left+.5:br.left>=copy.right-.5),labels};
    });
    all.push(got);
  }
  console.log("MOUNTED_INBOX_LOGICAL_START",JSON.stringify({width,dir,all}));
  // Inbox intentionally renders outstanding decisions before the server's
  // descending conversation heads; each identity still has its own count.
  const ordered=[latest[2],latest[0],latest[1]];
  assert.deepEqual(all.map(row=>row.thread),ordered.map(row=>row.thread));
  for(const [i,got] of all.entries()){
    const expected=ordered[i];
    assert.equal(got.dir,dir);assert.ok(got.focus&&got.badgeSide,JSON.stringify(got));
    assert.equal(got.count,expected.kind==="decision"?"":String(expected.count));
    assert.ok(got.labels.every(l=>l.contained&&l.hit),JSON.stringify(got));
  }
  assert.ok(all.every(row=>row.labels.every(l=>Math.abs(l.start)<=1)),JSON.stringify(all));
  assert.match(all[2].labels[1].text,new RegExp(group));
  await p.keyboard.press("Escape");await dialog.waitFor({state:"hidden"});assert.deepEqual(posts,[]);
  assert.ok(!reads.includes("conversation")&&!reads.includes("messages"));
});
