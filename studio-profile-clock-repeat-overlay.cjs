const fs=require("node:fs"),assert=require("node:assert/strict");
const path=process.argv[2],patch=[
  [
    "  // A truly selected part of the changed clock still retires the passage.\n  const changed=await select(true);",
    "  await refresh(65);await caption.filter({hasText:\"2m ago\"}).waitFor();\n  const repeated=await state();console.log(\"PROFILE_CLOCK_BOUNDARY_REPEAT\",JSON.stringify({surface,backward,before,repeated}));\n  assert.deepEqual(repeated,{text:before.text,range:1,collapsed:false,stable:true,sameStableEndpoint:true,focus:exit});\n  // A truly selected part of the changed clock still retires the passage.\n  const changed=await select(true);"
  ],
  [
    "  await refresh(65);await caption.filter({hasText:\"2m ago\"}).waitFor();\n  assert.ok(await p.evaluate(()=>getSelection().isCollapsed&&!getSelection().toString()));",
    "  await refresh(65);await caption.filter({hasText:\"3m ago\"}).waitFor();\n  assert.ok(await p.evaluate(()=>getSelection().isCollapsed&&!getSelection().toString()));"
  ]
];
let source=fs.readFileSync(path,"utf8");for(const [old,next] of patch){assert.equal(source.split(old).length,2);source=source.replace(old,()=>next);}fs.writeFileSync(path,source);
