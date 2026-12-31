
test("Team reader · mounted wide parked geometry diagnostic",async t=>{
  const width=1180,height=340;
  const {p,hold,refresh,wheel,screen,move,lane,cards,time,board}=await teamReaderDesk(t,width,height,false,{wheel:true});
  await p.evaluate(()=>{
    window.teamWideTrace=[];
    for(const name of ["scrollBy","scrollTo"]){
      const original=window[name];
      window[name]=function(...args){
        const before=scrollY,max=document.scrollingElement.scrollHeight-innerHeight;
        const result=original.apply(this,args);
        teamWideTrace.push({name,args,before,after:scrollY,max});
        return result;
      };
    }
    const original=Element.prototype.scrollIntoView;
    Element.prototype.scrollIntoView=function(...args){
      const before=scrollY,max=document.scrollingElement.scrollHeight-innerHeight,result=original.apply(this,args);
      teamWideTrace.push({name:"scrollIntoView",key:this.dataset.taskKey||this.id,args,before,after:scrollY,max});
      return result;
    };
    window.teamWideWheel=[];
    document.addEventListener("wheel",e=>{if(e.isTrusted&&e.deltaY===400)teamWideWheel.push(["wheel",scrollY]);},{capture:true,passive:true});
    document.addEventListener("scrollend",e=>{if(e.isTrusted&&e.target===document&&teamWideWheel.length)teamWideWheel.push(["end",scrollY]);},{capture:true,passive:true});
  });
  const sample=()=>board.evaluate(el=>{
    const a=document.activeElement,r=a.getBoundingClientRect();
    return {y:scrollY,max:document.scrollingElement.scrollHeight-innerHeight,focus:a.dataset.taskKey||a.id,top:r.top,bottom:r.bottom,
      cards:[...el.querySelectorAll(".team-card")].map(card=>{const r=card.getBoundingClientRect();return {key:card.dataset.taskKey,lane:card.closest("[data-lane]").dataset.lane,top:r.top,bottom:r.bottom,full:r.top>=0&&r.bottom<=innerHeight,hit:card.contains(document.elementFromPoint(r.x+r.width/2,Math.max(0,Math.min(innerHeight-1,r.y+r.height/2))))};}),
      trace:teamWideTrace.slice(),wheel:teamWideWheel.slice()};
  });
  const original=await sample(),release=await hold(()=>p.clock.fastForward(5200));
  await wheel(400);
  await p.waitForFunction(()=>teamWideWheel.at(-1)?.[0]==="end"&&teamWideWheel.at(-1)[1]===scrollY,null,{polling:20});
  const away=await screen(),park=await sample();
  assert.ok(away.bottom<0&&away.visible.length,JSON.stringify({original,park}));
  move();await release();
  const moved=await screen(),afterMove=await sample();
  time(now+65);cards[0].update="Cold start takes 7s longer on Android.";await refresh();
  const updated=await screen(),afterUpdate=await sample();
  lane("working").items.pop();lane("working").count--;await refresh();
  const removed=await screen(),afterRemove=await sample();
  console.log("TEAM_WIDE_PARK_TRACE",JSON.stringify({original,park,afterMove,afterUpdate,afterRemove}));
  assert.equal(moved.focus,"peer:32");assert.equal(updated.focus,"peer:32");
  assert.equal(removed.focus,"team-work");
  sameBoardReader(away,moved);sameBoardReader(moved,updated);
  if(moved.bottom<=0||moved.top>=height)sameBoardReader(moved,removed);
  else assert.ok(removed.top>=-.5&&removed.bottom<=height+.5);
});
