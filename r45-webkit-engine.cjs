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
    connect:(...args)=>webkit.connect(...args)
  }});
};
