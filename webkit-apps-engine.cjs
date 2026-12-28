// Test-only adapter for actual Safari/WebKit under an isolated network fence.
const Module=require("node:module");
const load=Module._load;
Module._load=function(request,parent,isMain){
  const mod=load.apply(this,arguments);
  if(request!=="playwright-core")return mod;
  const webkit=mod.webkit;
  const adapt=options=>{const {executablePath,args,...rest}=options||{};return rest;};
  const wrap=browser=>{
    const newPage=browser.newPage.bind(browser);
    browser.newPage=async opts=>{
      const page=await newPage({...opts,offline:false,ignoreHTTPSErrors:true});
      const route=page.route.bind(page);
      page.route=(matcher,handler,...rest)=>route(matcher,(r,request)=>{
        const u=new URL(r.request().url());
        // Renderer-local blob registries are not network requests. Only the
        // exact isolated synthetic origins and UUID paths are permitted.
        if(u.protocol==="blob:"&&["https://studio.example.invalid","https://apps.example.invalid"].includes(u.origin)&&
           /^https:\/\/(?:studio|apps)\.example\.invalid\/[0-9a-f-]{36}$/i.test(u.pathname))return r.continue();
        return handler(r,request);
      },...rest);
      return page;
    };
    return browser;
  };
  return Object.assign({},mod,{chromium:{
    launchServer:options=>webkit.launchServer(adapt(options)),
    launch:async options=>wrap(await webkit.launch(adapt(options))),
    connect:async(...args)=>wrap(await webkit.connect(...args))
  }});
};
