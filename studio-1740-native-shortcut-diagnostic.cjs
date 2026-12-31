
// Actual mounted current-destination semantics, rather than a mocked DOM.
// The fixture uses only fictional local reads, with no provider or mutation.
for(const width of [320,1180])test("Chats rail · native current shortcut and exact destination "+width,async t=>{
 const {p,start,channel,rail,handlers,user,posts}=await chatDesk(t,width);
 handlers.inbox=()=>({unread:1,latest:[{thread:"decision:13",id:20,kind:"decision",sender:"eng",title:"Fictional current decision",count:1}]});
 await start();await p.locator("#rail-inbox").waitFor();
 const measures=[];
 const current=async expected=>{
   const sample=await p.evaluate(()=>{
     const root=document.getElementById("chat-rail");
     const shortcuts=[document.getElementById("rail-inbox"),document.getElementById("rail-tasks")];
     const threads=[...root.querySelectorAll("[data-thread]")];
     return {rail:!root.hidden,shortcuts:shortcuts.map(e=>({id:e.id,current:e.classList.contains("current"),aria:e.getAttribute("aria-current"),visible:!!e.getClientRects().length})),
       visual:[...shortcuts.filter(e=>e.classList.contains("current")).map(e=>e.id),...threads.filter(e=>e.getAttribute("aria-current")==="true").map(e=>e.dataset.thread)],
       aria:[...root.querySelectorAll('[aria-current="true"]')].map(e=>e.dataset.thread||e.id)};
   });
   measures.push({expected,...sample});
   assert.deepEqual(sample.visual,expected);
   assert.deepEqual(sample.aria,expected);
   for(const x of sample.shortcuts)assert.equal(x.aria,x.current?"true":null);
 };
 await current(width<860?[]:["rail-inbox"]);
 await p.locator("#rail-tasks").press("Enter");
 await p.locator("#rail-board .task-card").first().waitFor();
 if(!await p.isVisible("#chat-rail"))await p.locator("#rail-back").press("Enter");
 await p.locator("#rail-tasks").waitFor();await current(["rail-tasks"]);
 await p.locator(channel).press("Enter");await p.waitForSelector("#messages article");
 await rail();await current(["group:7"]);
 await p.locator("#rail-inbox").press("Enter");await p.waitForSelector("#chat-inbox[open]");
 await current(["group:7"]);
 await p.keyboard.press("Escape");await p.waitForSelector("#chat-inbox",{state:"hidden"});
 await p.setViewportSize({width:width<860?1180:320,height:640});
 await rail();await current(["group:7"]);
 await p.locator("#rail-tasks").press("Enter");
 await rail();await current(["group:7"]);
 user.conversations=false;
 await p.clock.fastForward(5200);await p.waitForSelector("#show-chats",{state:"hidden"});
 await p.waitForSelector("#chat-rail",{state:"hidden"});
 assert.equal(await p.locator("#chat-rail").getByRole("button",{name:"Inbox",exact:true}).count(),0);
 console.log("RAIL_NATIVE_CURRENT",JSON.stringify({width,measures}));assert.deepEqual(posts,[]);
});
for(const width of [320,1180])test("Chats rail · no shortcut exposed without conversation access "+width,async t=>{
 const {p,open,user,posts,reads}=await portal(t,{width,role:"viewer"});
 user.conversations=false;await open();
 assert.ok(!await p.isVisible("#show-chats")&&!await p.isVisible("#chat-rail"));
 assert.equal(await p.locator("#chat-rail").getByRole("button",{name:"Inbox",exact:true}).count(),0);
 assert.equal(await p.locator("#chat-rail").getByRole("button",{name:"All tasks",exact:true}).count(),0);
 assert.ok(!reads.includes("conversation")&&!reads.includes("messages"));assert.deepEqual(posts,[]);
});
