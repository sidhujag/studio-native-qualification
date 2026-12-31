
for(const width of [320,1180])for(const scale of [1,3])for(const dir of ["ltr","rtl"])
test("Board Arabic ink bounds diagnostic "+width+" "+scale+" "+dir,async t=>{
  const p=await setup(t,width,760,scale,dir,"ready"),mark=p.locator(".team-face-mark");
  await p.evaluate(people=>make(people),[member("أَ")]);
  await p.locator(".team-owner").scrollIntoViewIfNeeded();
  const markRect=await mark.evaluate(e=>e.getBoundingClientRect().toJSON());
  const full=()=>p.screenshot({scale:"css",animations:"disabled",caret:"hide"});
  const initial=await geometry(p),out={};
  const shots=async cap=>{
    const capStyle=await p.addStyleTag({content:".team-face-mark{clip-path:"+cap+"!important}"});
    try{
      assert.deepEqual(await geometry(p),initial);
      const ink=await full();const hidden=await p.addStyleTag({content:".team-face-mark{color:transparent!important}"});
      try{return [ink,await full()]}finally{await hidden.evaluate(e=>e.remove())}
    }finally{await capStyle.evaluate(e=>e.remove())}
  };
  const measure=async (ref,actual)=>p.evaluate(async([ref,actual])=>{
    const decode=async bytes=>{
      const image=new Image();image.src="data:image/png;base64,"+btoa(bytes.map(b=>String.fromCharCode(b)).join(""));
      await image.decode();const c=document.createElement("canvas");c.width=image.naturalWidth;c.height=image.naturalHeight;
      const ctx=c.getContext("2d");ctx.drawImage(image,0,0);return {w:c.width,data:ctx.getImageData(0,0,c.width,c.height).data};
    };
    const [r,r0,a,a0]=await Promise.all([...ref,...actual].map(decode));
    let referenceStrong=0,actualStrong=0,missingStrong=0,newStrong=0,changed=0,maxRGB=0;
    const lost=[],changedAt=[];
    for(let i=0;i<r.data.length;i+=4){
      const delta=(x,y)=>Math.max(...[0,1,2].map(j=>Math.abs(x.data[i+j]-y.data[i+j])));
      const rInk=delta(r,r0),aInk=delta(a,a0),d=delta(r,a);
      if(rInk>32)referenceStrong++;if(aInk>32)actualStrong++;
      if(rInk>32&&aInk<=32){missingStrong++;lost.push([i/4%r.w,Math.floor(i/4/r.w),rInk,aInk]);}
      if(aInk>32&&rInk<=32)newStrong++;
      if(d){changed++;if(changedAt.length<80)changedAt.push([i/4%r.w,Math.floor(i/4/r.w),d,rInk,aInk]);maxRGB=Math.max(maxRGB,d);}
    }
    return {referenceStrong,actualStrong,missingStrong,newStrong,changed,maxRGB,lost,changedAt};
  },[ref.map(a=>[...a]),actual.map(a=>[...a])]);
  const ref=await shots("none");
  for(const cap of ["inset(-.15em)","inset(-.35em -.15em)","inset(-.5em -.15em)","inset(-.35em -.3em)","inset(-.5em -.3em)"]){
    out[cap]=await measure(ref,await shots(cap));
  }
  console.log("ARABIC_INK_BOUNDS",JSON.stringify({width,scale,dir,markRect,out}));
  assert.ok(Object.values(out).every(v=>v.referenceStrong>20&&v.actualStrong>0));
});
