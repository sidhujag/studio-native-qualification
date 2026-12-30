// Test-only direct launch adapter for synthetic intercepted HTTPS. Actual WebKit.
// Outbound sockets remain blocked by the isolated qualification runner.
const Module=require("node:module");
const load=Module._load;
Module._load=function(request,parent,isMain){
 const mod=load.apply(this,arguments);
 if(request!=="playwright-core")return mod;
 const webkit=mod.webkit;
 return Object.assign({},mod,{chromium:{
   launch:async(options)=>{const {executablePath,args,...rest}=options||{};
     const browser=await webkit.launch(rest),newPage=browser.newPage.bind(browser);
     browser.newPage=opts=>newPage({...opts,offline:false,ignoreHTTPSErrors:true});
     return browser;
   }
 }});
};
