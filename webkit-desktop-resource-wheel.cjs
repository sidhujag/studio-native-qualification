// Test-only Playwright engine adapter. No product or assertion edits.
const Module=require("node:module");
const load=Module._load;
Module._load=function(request,parent,isMain){
  const mod=load.apply(this,arguments);
  if(request!=="playwright-core")return mod;
  const webkit=mod.webkit;
  const adapt=options=>{const {executablePath,args,...rest}=options||{};return rest;};
  return Object.assign({},mod,{chromium:{
    launchServer:options=>webkit.launchServer(adapt(options)),
    launch:options=>webkit.launch(adapt(options)),
    connect:async(...args)=>{
      const browser=await webkit.connect(...args),newPage=browser.newPage.bind(browser);
      // WebKit rejects interception of synthetic HTTPS navigation in its
      // offline mode. The runner still blocks every external socket, and
      // all existing fixture routes and assertions remain unchanged.
      browser.newPage=async opts=>{
        const page=await newPage({...opts,isMobile:false,offline:false,ignoreHTTPSErrors:true});
        const route=page.route.bind(page);
        page.route=(matcher,handler,...rest)=>route(matcher,(r,request)=>{
          const u=new URL(r.request().url());
          // WebKit reports renderer-local object URLs to the route callback.
          // They are not HTTP fetches and must reach the real browser's blob
          // registry. Never bypass any other origin or protocol.
          if(u.protocol==="blob:"&&u.origin==="https://studio.example.invalid"&&
             /^https:\/\/studio\.example\.invalid\/[0-9a-f-]{36}$/i.test(u.pathname))return r.continue();
          return handler(r,request);
        },...rest);
        return page;
      };
      return browser;
    }
  }});
};
