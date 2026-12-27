"""Aggregate the same workflow attempt from durable ordinary GitHub job logs.
No artifacts or external writes. Run only in completion job, with Actions read token.
"""
import base64,collections,hashlib,json,os,pathlib,re,subprocess,sys
expected=json.loads(pathlib.Path("expected.json").read_text())
head,tree=expected["head"],expected["tree"]
modules=expected["modules"]
assert len(modules)==656 and len({m["name"] for m in modules})==656
regular=[m for m in modules if not m["rtc"]]
partitions={str(i):regular[i::10] for i in range(10)}
partitions["rtc"]=[m for m in modules if m["rtc"]]
repo,run,attempt=(os.environ[k] for k in ("GITHUB_REPOSITORY","GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT"))
assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo) and run.isdecimal() and attempt.isdecimal()
def api(path,*flags):
    return subprocess.check_output(["gh","api",*flags,path])
jobs=[j for page in json.loads(api(f"repos/{repo}/actions/runs/{run}/attempts/{attempt}/jobs?per_page=100","--paginate","--slurp")) for j in page["jobs"]]
errors=[]; totals=collections.Counter(); verified={}
keys=("ran","passed","failures","errors","skipped","expected_failures","unexpected_successes")
def one(partition, job):
    if job["conclusion"]!="success":
        errors.append(f"{partition}: job {job['conclusion']}")
    raw=api(f"repos/{repo}/actions/jobs/{job['id']}/logs","--allow-escape-sequences").decode(errors="strict")
    manifest=[]; summaries=[]; rows=[]; logs=collections.defaultdict(dict)
    for line in raw.splitlines():
        # GitHub adds the RFC3339 timestamp before actual stdout.
        body=re.sub(r"^\d{4}-\d\d-\d\dT\S+\s+","",line)
        if body.startswith("QUAL_MANIFEST "):manifest.append(json.loads(body.removeprefix("QUAL_MANIFEST ")))
        elif body.startswith("QUAL_SUMMARY "):summaries.append(json.loads(body.removeprefix("QUAL_SUMMARY ")))
        elif body.startswith("QUAL_RESULT "):rows.append(json.loads(body.removeprefix("QUAL_RESULT ")))
        elif body.startswith("QUAL_LOG "):
            _,name,index,content=body.split(" ",3)
            index=int(index)
            assert index>=0 and index not in logs[name],(partition,name,index)
            logs[name][index]=base64.b64decode(content,validate=True)
    assert len(manifest)==len(summaries)==1,partition
    m,summary=manifest[0],summaries[0]
    for v in (m,summary):
        assert (v["head"],v["tree"],v["partition"])==(head,tree,partition), v
    assert m["modules"]==partitions[partition],partition
    assert m["shards"]==(1 if partition=="rtc" else 2) and m["timeout"]==1200
    canon=lambda x:re.sub(r"[-_.]+","-",x).lower()
    assert sorted((canon(n),v) for n,v in m["packages"])==sorted((canon(n),v) for n,v in expected["packages"])
    assert m["python"].split()[0]=="3.14.11" and dict(m["extensions"])==dict(expected["extensions"])
    assert all(m["fixture"][k]==v for k,v in expected["fixture"].items() if k!="server_version")
    assert m["fixture"]["server_version"].split()[0]=="19.0"
    names={v["name"]:v["sha256"] for v in partitions[partition]}
    assert len(rows)==len(names)==len({r["module"] for r in rows}) and {r["module"] for r in rows}==set(names)
    assert set(logs)==set(names)
    local=collections.Counter()
    for row in rows:
        name=row["module"]
        assert name not in verified and row["fixture_sha256"]==names[name],name
        chunks=logs[name]
        assert set(chunks)==set(range(len(chunks))),name
        data=b"".join(chunks[i] for i in range(len(chunks)))
        assert hashlib.sha256(data).hexdigest()==row["log_sha256"],name
        text=data.decode(errors="replace")
        ran_matches=list(re.finditer(r"^Ran (\d+) tests? in ([0-9.]+)s\s*$",text,re.M))
        ran=int(ran_matches[-1][1]) if ran_matches else None
        clean=(row.get("exit_code")==0 and row.get("footer")=="OK" and not row.get("timed_out") and
               not row.get("canceled") and not row.get("cleanup_failure") and not row.get("descendant_cleanup")
               and not row.get("added_schemas") and not row.get("missing_schemas") and row.get("leftover_sessions")==0
               and ran and ran==row.get("ran")==row.get("passed") and
               not any(row.get(k) for k in keys[2:]) and bool(re.search(r"^OK\s*$",text[ran_matches[-1].end():],re.M)))
        if not clean:errors.append(f"{partition}: red or incomplete {name}")
        for k in keys:local[k]+=row.get(k) or 0
        verified[name]=dict(job=job["id"],result=row)
    assert summary["modules"]==summary["expected"]==len(names) and summary["counts"]==dict(local)
    if summary["red"] or summary["cleanup"]:errors.append(f"{partition}: reported red/cleanup {summary['red']} {summary['cleanup']}")
    totals.update(local)
    print(f"Verified partition {partition}: {len(names)} modules, {dict(local)}",flush=True)
for part in partitions:
    found=[j for j in jobs if j["name"]=="native-"+part]
    if len(found)!=1:errors.append(f"{part}: expected exactly one current-attempt job, found {len(found)}");continue
    try:one(part,found[0])
    except Exception as exc:errors.append(f"{part}: verification invalid {exc!r}")
missing=sorted({m["name"] for m in modules}-verified.keys())
if missing:errors.append(f"Missing exact modules: {', '.join(missing)}")
result=dict(head=head,tree=tree,attempt=int(attempt),verified_modules=len(verified),expected_modules=len(modules),counts=dict(totals),errors=errors)
# Durable, machine-readable aggregate and exact per-module references, with no
# artifact upload. Full raw log chunks remain in their originating job logs.
for name,row in sorted(verified.items()):
    print("QUAL_AGGREGATE_MODULE "+json.dumps(dict(name=name,job=row["job"],sha256=row["result"]["log_sha256"]),separators=(",",":")))
print("QUAL_AGGREGATE "+json.dumps(result,separators=(",",":")),flush=True)
with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
    f.write(f"# Native V20 qualification\n\nExact head: `{head}`\n\nTree: `{tree}`\n\n")
    f.write(f"Verified {len(verified)}/{len(modules)} modules in current attempt. Test executions, not unique names: `{json.dumps(dict(totals))}`.\n\n")
    if errors:f.write("**HOLD / incomplete or red**\n\n"+"\n".join("- "+e for e in errors)+"\n")
    else:f.write("**All exact native Python modules passed; zero skips/errors/cleanup failures.** Other browser, performance and reviewer gates remain separate.\n")
sys.exit(bool(errors))
