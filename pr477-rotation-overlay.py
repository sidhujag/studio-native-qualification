from pathlib import Path
p=Path('tests/apps_shell.cjs'); s=p.read_text()
a='test("Shared card · returning after rotation keeps a visible launcher in reach",async t=>{'
z='\nfor(const scale of [1,3])\ntest("Attachment keyboard · backward from Attach'
start=s.index(a); end=s.index(z,start); stock=s[start:end]; assert stock.endswith('});\n')
old='''  const b=await pane.boundingBox();
  await p.mouse.move(b.x+b.width/2,b.y+b.height/2);await p.mouse.wheel(0,-320);
  await p.waitForFunction(sel=>document.querySelector(sel).getBoundingClientRect().top>innerHeight,open);
  const top=await pane.evaluate(el=>el.scrollTop);
  await view();await close();
  assert.equal(await pane.evaluate(el=>el.scrollTop),top);'''
new='''  await pane.evaluate((el,sel)=>{
    const trace=[],initial=el.scrollTop;
    let wheel=false,settled=false;
    function sample(stage,e){
      const launcher=document.querySelector(sel),clip=el.getBoundingClientRect();
      const r=launcher.getBoundingClientRect();
      const row=[...el.children].find(c=>c.dataset.message&&c.getBoundingClientRect().bottom>clip.top);
      const record={stage,at:performance.now(),trusted:e?.isTrusted??null,delta:e?.deltaY??null,
        scroll:el.scrollTop,max:el.scrollHeight-el.clientHeight,clip:[clip.top,clip.bottom],
        launcher:[r.top,r.bottom],viewport:[innerWidth,innerHeight],focused:document.activeElement===launcher,
        anchor:row&&{id:row.dataset.message,offset:row.getBoundingClientRect().top-clip.top}};
      trace.push(record);return record.scroll;
    }
    window.rotationTrace={trace,sample,get settled(){return settled;}};
    sample('before-wheel');
    el.addEventListener('wheel',e=>{if(e.isTrusted&&e.deltaY<0)wheel=true;sample('wheel',e);},{capture:true,passive:true});
    el.addEventListener('scroll',e=>sample('scroll',e),{passive:true});
    el.addEventListener('scrollend',e=>{
      sample('scrollend',e);
      if(wheel&&e.isTrusted&&el.scrollTop<initial&&document.querySelector(sel).getBoundingClientRect().top>innerHeight)settled=true;
    });
  },open);
  try{
    const b=await pane.boundingBox();
    await p.mouse.move(b.x+b.width/2,b.y+b.height/2);await p.mouse.wheel(0,-320);
    await p.waitForFunction(sel=>document.querySelector(sel).getBoundingClientRect().top>innerHeight,open);
    await p.evaluate(()=>window.rotationTrace.sample('first-offscreen'));
    await p.waitForFunction(()=>window.rotationTrace.settled);
    const top=await p.evaluate(()=>window.rotationTrace.sample('before-open'));
    assert.ok(await p.locator(open).evaluate(el=>document.activeElement===el));
    await view();await p.evaluate(()=>window.rotationTrace.sample('opened'));
    await close();
    const closed=await p.evaluate(()=>window.rotationTrace.sample('closed'));
    assert.equal(closed,top);
  }finally{
    console.log('ROTATION_READER_TRACE '+JSON.stringify(await p.evaluate(()=>window.rotationTrace.trace)));
  }'''
assert stock.count(old)==1
clone=stock.replace(a,'test("Diagnostic · settled rotation reader preserves exact scroll",async t=>{',1).replace(old,new,1)
assert clone.count("await p.waitForFunction(()=>window.rotationTrace.settled);")==1
immediate=clone.replace("settled rotation reader","immediate rotation reader").replace("    await p.waitForFunction(()=>window.rotationTrace.settled);\n","",1)
p.write_text(s[:end]+'\n'+clone+'\n'+immediate+s[end:])
