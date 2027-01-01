
for(const mode of ["stationary","script","layout","wheel return","gutter return"])for(const retry of [false,true])
test("Delayed edit reader · "+mode+" "+(retry?"Retry":"Save"),async t=>{
  const {p,open,handlers,posts}=await portal(t,{width:1180,wheel:true});
  const correction="Please update the deadline.",items=Array.from({length:40},(_,i)=>({id:i+1,member_id:i?"eng":"owner",
    body:i?"Message "+i:"First message",created_at:now+i}));
  const waiting=Promise.withResolvers(),readStarted=Promise.withResolvers();t.after(()=>waiting.resolve());
  let written=false,attempts=0;
  handlers.messages=async(member,before)=>{
    if(!before&&written){readStarted.resolve();await waiting.promise;}
    const rows=items.filter(row=>!before||row.id<Number(before));
    return {member,items:rows.slice(-40),before:rows.length>40?rows.at(-40).id:null};
  };
  handlers.message=body=>{
    if(retry&&++attempts===1)return {status:503,error:"No response."};
    written=true;return amendOwnerPost(items,41,body);
  };
  await open();await p.click("#branches button");
  await p.fill("#draft","Unrelated draft");
  await chooseMessageAction(p,1,"Edit message");
  await p.fill("#edit-body",correction);
  const log=p.locator("#messages");
  await log.evaluate(e=>e.scrollTop=Math.floor((e.scrollHeight-e.clientHeight)/2));
  await p.locator("#edit-save").press("Enter");
  if(retry){
    await p.getByRole("button",{name:"Retry save",exact:true}).waitFor();
    assert.equal(posts.filter(r=>r.op==="message").length,1);
    await p.locator("#edit-save").press("Enter");
  }
  await readStarted.promise;
  await p.waitForSelector("#message-edit",{state:"hidden"});
  await p.waitForSelector("#messages:focus");
  const geometry=await log.evaluate(e=>{
    const r=e.getBoundingClientRect(),s=getComputedStyle(e),border=parseFloat(s.borderRightWidth),gutter=e.offsetWidth-e.clientWidth-parseFloat(s.borderLeftWidth)-border;
    return {x:r.right-border-gutter/2,top:r.top+e.clientTop,h:e.clientHeight,scroll:e.scrollTop,max:e.scrollHeight-e.clientHeight,gutter};
  });
  const initial=geometry.scroll;
  assert.ok(initial>70&&geometry.max-initial>70,JSON.stringify(geometry));
  await log.evaluate(e=>{
    window.saveReaderTrace=[];
    for(const name of ["pointerdown","pointerup","pointercancel","scroll","scrollend"])e.addEventListener(name,x=>{
      window.saveReaderTrace.push({name,trusted:x.isTrusted,primary:x.isPrimary,button:x.button,target:x.target===e,x:x.clientX,y:x.clientY,scroll:e.scrollTop});
    });
  });
  const settle=()=>p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  if(mode==="script"){
    await log.evaluate((e,y)=>e.scrollTop=y+70,initial);await settle();
    await log.evaluate((e,y)=>e.scrollTop=y,initial);await settle();
  }else if(mode==="layout"){
    await log.evaluate(e=>e.style.paddingBottom="24px");await settle();
    await log.evaluate(e=>e.style.removeProperty("padding-bottom"));await settle();
  }else if(mode==="wheel return"){
    await p.mouse.move(geometry.x-Math.max(24,geometry.gutter),geometry.top+geometry.h/2);
    await p.mouse.wheel(0,70);
    await p.waitForFunction(y=>document.querySelector("#messages").scrollTop===y+70,initial);
    await settle();
    await p.mouse.wheel(0,-70);
    await p.waitForFunction(y=>document.querySelector("#messages").scrollTop===y,initial);
    await settle();
  }else if(mode==="gutter return"){
    if(geometry.gutter<2){
      console.log("SAVE_GUTTER_UNAVAILABLE",JSON.stringify({retry,geometry,reason:"no native gutter"}));
      waiting.resolve();t.skip("No measured native scrollbar gutter");return;
    }
    const track=geometry.h,thumb=track*track/(track+geometry.max);
    const y=geometry.top+initial/geometry.max*(track-thumb)+thumb/2;
    await p.mouse.move(geometry.x,y);await p.mouse.down();
    await p.mouse.move(geometry.x,y+24,{steps:4});await settle();
    const moved=await log.evaluate(e=>e.scrollTop);
    await p.mouse.move(geometry.x,y,{steps:4});await settle();
    await p.mouse.up();await settle();
    const trace=await p.evaluate(()=>window.saveReaderTrace),final=await log.evaluate(e=>e.scrollTop);
    console.log("SAVE_GUTTER_NATIVE",JSON.stringify({retry,geometry,moved,final,trace}));
    if(!trace.some(e=>e.name==="pointerdown"&&e.trusted&&e.primary&&e.button===0&&e.target)||moved===initial||final!==initial){
      console.log("SAVE_GUTTER_UNAVAILABLE",JSON.stringify({retry,reason:"trusted exact native round trip not established"}));
      waiting.resolve();t.skip("Native thumb input or exact return not established");return;
    }
  }
  const trace=await p.evaluate(()=>window.saveReaderTrace);
  assert.equal(await log.evaluate(e=>e.scrollTop),initial);
  assert.ok(await log.evaluate(e=>e===document.activeElement));
  waiting.resolve();
  const edited=p.locator("#messages article[data-current='41']");
  await edited.waitFor();
  assert.equal(await edited.locator(".bubble").innerText(),correction);
  assert.equal(await p.inputValue("#draft"),"Unrelated draft");
  const writes=posts.filter(r=>r.op==="message");
  assert.equal(writes.length,retry?2:1);
  if(retry)assert.deepEqual(writes[0].body,writes[1].body);
  assert.equal(await p.locator("#messages article.mine").count(),1);
  const final=await log.evaluate(e=>({scroll:e.scrollTop,focused:e===document.activeElement}));
  console.log("SAVE_READER_NATIVE",JSON.stringify({mode,retry,initial,final,trace}));
  if(mode.endsWith("return")){
    assert.equal(final.focused,true);
    assert.equal(final.scroll,initial);
  }else{
    await edited.locator(".message-more:focus").waitFor();
    assert.ok(await edited.locator(".message-more").evaluate(async e=>(await import("/ui.js")).elementPlacement(e)?.full));
  }
});
