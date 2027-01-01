// Fictional authored text, detached static markup only.
const {before,after,test}=require('node:test');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const {rasterChange,restoredRaster}=require('./support/static_raster.cjs');
const portal=path.resolve(__dirname,'../portal');
const css=['style','apps'].map(f=>fs.readFileSync(path.join(portal,f+'.css'),'utf8')).join('\n');
const apps=fs.readFileSync(path.join(portal,'apps.js'),'utf8'),ui=fs.readFileSync(path.join(portal,'ui.js'),'utf8');
const nodeSource=ui.match(/export function node\(tag, cls, value\) \{[\s\S]*?\n\}/)[0].replace('export ','');
const paraSource=apps.match(/^  function articleParagraph\(value\)\{[\s\S]*?^  \}/m)[0];
let browser;
before(async()=>browser=await chromium.launch({executablePath:process.env.CHROME_PATH}));
after(()=>browser?.close());
for(const [width,scale] of [[240,3],[320,2],[1180,1]])for(const direction of ['ltr','rtl'])for(const separator of ['\u2029','\u2028'])for(const lines of [['A!', 'שלום 2!'],['مرحبا 2!','A!']])
test(`Same position separator ${separator.codePointAt(0).toString(16)} ${width}px ${scale}× ${direction} ${lines.join(' ')}`,async t=>{
 const height=760,page=await browser.newPage({viewport:{width,height},offline:true,serviceWorkers:'block',reducedMotion:'reduce'});t.after(()=>page.close());const requests=[];await page.route('**/*',r=>{requests.push(r.request().url());return r.abort()});
 await page.setContent('<!doctype html><html dir="'+direction+'"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+css+'</style><main class="ap-panel" style="height:'+height+'px"><div class="ap-scroll" style="grid-row:3"><div class="ap-content"><div class="ap-result"><article class="ap-article"><h4>Fictional title</h4><p id="prose"></p></article></div></div></div></main></html>');
 const source=lines.join(separator),field=page.locator('#prose'),size=await field.evaluate((e,scale)=>parseFloat(getComputedStyle(e).fontSize)*scale,scale);
 const capture=()=>page.screenshot({scale:'css',animations:'disabled',caret:'hide'});
 async function observe(candidate){
  const m=await field.evaluate(async(e,{source,lines,size,nodeSource,paraSource,candidate})=>{
   const make=new Function(nodeSource+'\n'+paraSource+'\nreturn articleParagraph')(),next=candidate?make(source):document.createElement('p');
   if(!candidate)next.textContent=source;next.id=e.id;next.style.fontSize=size+'px';e.replaceWith(next);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
   const node=next.firstChild.nodeType===Node.TEXT_NODE?next.firstChild:next.firstChild.firstChild,b=next.getBoundingClientRect(),card=next.closest('.ap-result').getBoundingClientRect();
   function glyph(i){const r=new Range();r.setStart(node,i);r.setEnd(node,i+1);const rects=[...r.getClientRects()].filter(q=>q.width>0&&q.height>0);if(rects.length!==1)throw Error('Expected one positive glyph rect');return rects[0]}
   let offset=0;const boxes=lines.map(line=>{const first=glyph(offset),last=glyph(offset+line.length-1),all=[];for(let i=0;i<line.length;i++)if(!/\s/.test(line[i]))all.push(glyph(offset+i));offset+=line.length+1;return {order:Math.sign(last.left+last.right-first.left-first.right),top:first.top-b.top,sameLine:Math.min(first.bottom,last.bottom)>Math.max(first.top,last.top)+.5,contained:all.every(g=>g.left>=b.left-.5&&g.right<=b.right+.5&&g.top>=b.top-.5&&g.bottom<=b.bottom+.5),hit:all.every(g=>next.contains(document.elementFromPoint(g.x+g.width/2,g.y+g.height/2))),region:{left:Math.floor(Math.min(...all.map(g=>g.left))),right:Math.ceil(Math.max(...all.map(g=>g.right))),top:Math.floor(Math.min(...all.map(g=>g.top))),bottom:Math.ceil(Math.max(...all.map(g=>g.bottom)))}}});
   const range=new Range();range.selectNodeContents(next);const selection=getSelection();selection.removeAllRanges();selection.addRange(range);const copied=selection.toString();selection.removeAllRanges();
   return {boxes,text:next.textContent,copied,rect:b.toJSON(),card:card.toJSON(),children:next.children.length};
  },{source,lines,size,nodeSource,paraSource,candidate});
  const on=await capture();await field.evaluate(e=>{e.style.setProperty('color','transparent','important');e.style.setProperty('text-shadow','none','important')});let off;try{off=await capture()}finally{await field.evaluate(e=>{e.style.removeProperty('color');e.style.removeProperty('text-shadow')})}
  const paints=[];for(const e of m.boxes)paints.push(await rasterChange(page,on,off,e.region));
  const bound=b=>({left:Math.floor(b.left),right:Math.ceil(b.right),top:Math.floor(b.top),bottom:Math.ceil(b.bottom)});
  const para=await rasterChange(page,on,off,bound(m.rect)),card=await rasterChange(page,on,off,bound(m.card));
  restoredRaster(await rasterChange(page,on,await capture()));
  return {m,paints,para,card};
 }
 const old=await observe(false),now=await observe(true);console.log('SAME_POSITION_CARD_COMPARE',JSON.stringify({width,scale,direction,separator:separator.codePointAt(0),lines,old,now}));
 assert.equal(old.m.rect.x,now.m.rect.x);assert.equal(old.m.rect.y,now.m.rect.y);assert.equal(old.m.rect.width,now.m.rect.width);
 for(const [i,e] of now.m.boxes.entries()){const b=old.m.boxes[i];assert.ok(b.sameLine&&e.sameLine&&b.contained&&e.contained&&b.hit&&e.hit);assert.equal(e.order,b.order);assert.ok(old.paints[i].insideChanged>0&&now.paints[i].insideChanged>0);}
 assert.equal(Math.sign(now.m.boxes[1].top-now.m.boxes[0].top),Math.sign(old.m.boxes[1].top-old.m.boxes[0].top));
 for(const v of [old,now]){assert.equal(v.m.text,source);assert.equal(v.m.copied,source);assert.equal(v.card.outsideMaxRGB,0,'no ink outside actual result card');}
 assert.equal(now.m.children,1);assert.deepEqual(requests,[]);
});
