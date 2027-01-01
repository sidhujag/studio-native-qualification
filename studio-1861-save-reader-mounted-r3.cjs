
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
  const stage=name=>console.log("SAVE_READER_STAGE",JSON.stringify({mode,retry,name}));
  stage("open");await open();await p.click("#branches button");
  await p.fill("#draft","Unrelated draft");
  await chooseMessageAction(p,1,"Edit message");
  await p.fill("#edit-body",correction);
  const log=p.locator("#messages");
  await log.evaluate(e=>e.scrollTop=Math.floor((e.scrollHeight-e.clientHeight)/2));
  stage("submit");await p.locator("#edit-save").press("Enter");
  if(retry){
    stage("retry visible");const retryButton=p.getByRole("button",{name:"Retry save",exact:true});await retryButton.waitFor();
    // The pending first submission already changes the button's label.
    // Wait for the actual uncertain readback and enabled retry, not merely
    // the visible caption of a disabled in-flight action.
    await p.waitForFunction(()=>{const b=document.getElementById("edit-save");return !b.disabled&&b.textContent==="Retry save"&&document.getElementById("edit-status").textContent==="Save unconfirmed. Retry this edit or close.";});
    assert.equal(posts.filter(r=>r.op==="message").length,1);assert.ok(await retryButton.isEnabled());
    stage("retry submit");await retryButton.press("Enter");
  }
  stage("await refresh");let timer;
  try{await Promise.race([readStarted.promise,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error("No held refresh after save/retry")),15000);})]);}
  finally{clearTimeout(timer);}
  stage("refresh held");
  await p.waitForSelector("#message-edit",{state:"hidden"});
  await p.waitForSelector("#messages:focus");stage("log focused");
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
  const observe=()=>log.evaluate(e=>{
    const bounds=e.getBoundingClientRect(),top=bounds.top+e.clientTop,bottom=top+e.clientHeight;
    const visible=[...e.querySelectorAll("article[data-message]")].map(row=>{
      const bubble=row.querySelector(".bubble");if(!bubble)return null;
      const r=bubble.getBoundingClientRect(),rr=row.getBoundingClientRect();
      const y=(Math.max(r.top,top)+Math.min(r.bottom,bottom))/2,x=r.left+r.width/2;
      return {id:row.dataset.message,body:bubble.innerText,y:Math.round(rr.top-bounds.top),rawY:rr.top-bounds.top,viewportY:Math.round(rr.top),
        h:Math.round(rr.height),full:r.top>=top&&r.bottom<=bottom,hit:r.bottom>top&&r.top<bottom&&row.contains(document.elementFromPoint(x,y))};
    }).filter(x=>x?.hit);
    return {scroll:e.scrollTop,portTop:Math.round(bounds.top),max:e.scrollHeight-e.clientHeight,focused:e===document.activeElement,visible};
  });
  const before=await observe();
  assert.ok(before.visible.some(r=>r.full&&r.hit),JSON.stringify(before));
  stage("refresh release");waiting.resolve();
  const edited=p.locator("#messages article[data-current='41']");
  await edited.waitFor();
  assert.equal(await edited.locator(".bubble").innerText(),correction);
  assert.equal(await p.inputValue("#draft"),"Unrelated draft");
  const writes=posts.filter(r=>r.op==="message");
  assert.equal(writes.length,retry?2:1);
  if(retry)assert.deepEqual(writes[0].body,writes[1].body);
  assert.equal(await p.locator("#messages article.mine").count(),1);
  await settle();
  const final=await observe();
  const anchor=before.visible.find(r=>r.full&&r.hit),same=final.visible.find(r=>r.id===anchor.id);
  console.log("SAVE_READER_NATIVE",JSON.stringify({mode,retry,initial,before,final,anchor,same,rawOffsetRetained:final.scroll===initial,trace}));
  if(mode.endsWith("return")){
    assert.equal(final.focused,true);
    assert.ok(same?.full&&same?.hit,JSON.stringify({anchor,same,final}));
    assert.deepEqual([same.id,same.body,same.h],[anchor.id,anchor.body,anchor.h]);
    // rememberPosition compares two independently rounded CSS-pixel row
    // origins and applies their integer difference to native scrollTop.
    // The raw residual from those two rounds is bounded by one CSS pixel;
    // exact row identity, full bubble visibility, hit and focus stay strict.
    assert.ok(Math.abs(same.rawY-anchor.rawY)<=1,JSON.stringify({anchor,same,rawDelta:same.rawY-anchor.rawY}));
  }else{
    await edited.locator(".message-more:focus").waitFor();
    assert.ok(await edited.locator(".message-more").evaluate(async e=>(await import("/ui.js")).elementPlacement(e)?.full));
  }
});
