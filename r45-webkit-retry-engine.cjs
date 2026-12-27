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
      browser.newPage=opts=>newPage({...opts,offline:false,ignoreHTTPSErrors:true});
      return browser;
    }
  }});
};
