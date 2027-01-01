const fs=require("node:fs"),assert=require("node:assert/strict");
const path=process.argv[2],patch=[
  [
    "assert.equal(await pick(\"Ordinary reference note\").locator(\"strong\").evaluate(el=>getComputedStyle(el).webkitLineClamp),\"2\");",
    "const ordinary=pick(\"Ordinary reference note\");\n  assert.equal(await ordinary.locator(\"strong\").innerText(),\"Ordinary reference note\");\n  assert.equal(await ordinary.locator(\"strong\").evaluate(el=>getComputedStyle(el).webkitLineClamp),\"none\");\n  assert.equal(await ordinary.locator(\".ap-copy small\").evaluate(el=>getComputedStyle(el).webkitLineClamp),\"3\");",
    2
  ],
  [
    "for(const row of results)assert.equal(row.clamp,row.copyWidth<=16*row.copyFont?\"none\":\"2\",JSON.stringify(row));",
    "for(const row of results)assert.equal(row.clamp,\"none\",JSON.stringify(row));",
    1
  ],
  [
    "assert.equal(short.clamp,short.constrained?\"none\":\"2\");",
    "assert.equal(short.clamp,\"none\");",
    1
  ],
  [
    "  // Keep ordinary notes and all descriptions compact. Only the actual\n  // constrained text column of a Guide (like a Lesson) reveals full titles.",
    "  // All exact published titles are now readable in full, regardless of\n  // width. Ordinary descriptions remain compact previews.",
    1
  ]
];
let source=fs.readFileSync(path,"utf8");for(const [old,next,n] of patch){assert.equal(source.split(old).length-1,n);source=source.replaceAll(old,()=>next);}fs.writeFileSync(path,source);
