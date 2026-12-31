from pathlib import Path
p=Path("portal/app.js")
s=p.read_text()
def update_once(s,old,new):
    assert s.count(old)==1,(old,s.count(old))
    return s.replace(old,new,1)
s=update_once(s,'  reauth.hidden=renewed;', '  window.expiryPhase?.("settings.beforeWarning");\n  reauth.hidden=renewed;\n  window.expiryPhase?.("settings.afterWarning");')
old='        $("reauth").hidden=false;\n        hosting.update();\n        if($("resources").open)pool.update();'
if old in s:
    s=update_once(s,old,'        window.expiryPhase?.("timer.beforeWarning");\n        $("reauth").hidden=false;\n        window.expiryPhase?.("timer.afterWarning");\n        hosting.update();\n        if($("resources").open)pool.update();\n        window.expiryPhase?.("timer.afterControls");')
p.write_text(s)
p=Path("portal/resources.js")
s=p.read_text()
boundary='  function update(){'
assert s.count(boundary)==1
prefix,tail=s.split(boundary,1)
old='    const reveal=retiring&&elementPlacement(active)?.full;'
assert old in tail
tail=tail.replace(old,old+'\n    window.expiryPhase?.("resources.before",{retiring,reveal});',1)
old='    resourceControls();'
tail=tail.replace(old,old+'\n    window.expiryPhase?.("resources.afterControls",{retiring,reveal});',1)
old='      next?.focus({preventScroll:true});'
tail=tail.replace(old,old+'\n      window.expiryPhase?.("resources.focus",{retiring,reveal,next:next?.id});',1)
old='        revealResourceControl(next);'
tail=tail.replace(old,old+'\n      window.expiryPhase?.("resources.revealDone",{retiring,reveal,next:next?.id});',1)
p.write_text(prefix+boundary+tail)
p=Path("tests/cloud_portal.cjs")
s=p.read_text()
boundary='test("Settings resource expiry retires only current edit focus · "+width+" "+mode,async t=>{'
assert s.count(boundary)==1
prefix,tail=s.split(boundary,1)
old=' const before=await geo(target);assert.ok(before.same&&before.full&&before.hit&&!before.disabled,JSON.stringify(before));'
new=''' await p.evaluate(async()=>{const {elementPlacement}=await import("/ui.js");
   window.expiryTrace=[];window.expiryPhase=(phase,details={})=>{
     const active=document.activeElement,r=active.getBoundingClientRect(),next=document.getElementById("resource-refresh"),n=next.getBoundingClientRect();
     const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
     expiryTrace.push({phase,...details,time:Date.now(),active:active.id||active.tagName,full:elementPlacement(active)?.full,hit:hit?.id||hit?.tagName,activeRect:r.toJSON(),refreshRect:n.toJSON(),refreshFull:elementPlacement(next)?.full,warning:!document.getElementById("reauth").hidden,y:scrollY,h:innerHeight});
   };expiryPhase("fixture.before");
 });
'''+old
assert old in tail
tail=tail.replace(old,new,1)
old=' const next=mode==="newer outside"?target:refresh,after=await geo(next);'
new=old+'''
 await p.evaluate(()=>expiryPhase("fixture.after"));
 console.log("EXPIRY_PHASE_TRACE",JSON.stringify({width,mode,variant:process.env.LANE,trace:await p.evaluate(()=>expiryTrace)}));'''
assert old in tail
tail=tail.replace(old,new,1)
p.write_text(prefix+boundary+tail)
