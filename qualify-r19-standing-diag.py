"""Disposable exact-tree native qualification, isolated database per parallel lane."""
import argparse, base64, collections, concurrent.futures, hashlib, json, os, pathlib, queue, re, signal, subprocess, sys, threading, time, uuid
from importlib.metadata import distributions
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

p=argparse.ArgumentParser()
p.add_argument("--shards",type=int,default=2)
p.add_argument("--partition",required=True,choices=[str(i) for i in range(10)]+["rtc"])
p.add_argument("--expected",required=True)
p.add_argument("--timeout",type=float,default=1200)
p.add_argument("--recycle",type=int,default=12)
p.add_argument("--output",required=True)
a=p.parse_args()
assert 1<=a.shards<=2 and a.timeout==1200 and (a.partition!="rtc" or a.shards==1)
expected=json.loads(pathlib.Path(a.expected).read_text())
repo=pathlib.Path.cwd()
out=pathlib.Path(a.output).resolve()
out.mkdir(mode=0o700)
def git(*args): return subprocess.check_output(["git",*args],text=True).strip()
head,tree=git("rev-parse","HEAD"),git("rev-parse","HEAD^{tree}")
assert not git("status","--porcelain"),"Qualify only the clean published tree"
assert (head,tree)==(expected["head"],expected["tree"])==("70fc677a514bc19c780bf73dee267fa30fba1197","4c004bbf5e31583a8dd7fc2a7f61f136301204fa")
assert sys.version_info[:3]==(3,14,11) and sys.version==expected['python'],sys.version
import sqlite3
assert sqlite3.sqlite_version=='3.55.0' and hasattr(sqlite3.Connection,'serialize')
def canon(name):return re.sub(r"[-_.]+","-",name).lower()
assert sorted((canon(d.metadata["Name"]),d.version) for d in distributions())==sorted((canon(n),v) for n,v in expected["packages"])
dsn=os.environ["STUDIO_TEST_PG_URL"]
params=conninfo_to_dict(dsn)
assert set(params)=={"host","port","dbname","user","sslmode"}
assert params["host"]=="127.0.0.1" and params["user"]=="studio_app" and params["dbname"]=="studio_fixture" and params["sslmode"]=="disable"
assert not any(os.environ.get(k) for k in ("PGHOSTADDR","PGSERVICE","PGOPTIONS"))
admin_dsn=make_conninfo(dsn,dbname="postgres",user="studio_admin")
with psycopg.connect(dsn) as db:
    assert db.info.hostaddr=="127.0.0.1" and db.info.dbname=="studio_fixture"
    assert db.execute("SELECT current_user").fetchone()==("studio_app",)
    assert db.execute("SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls) FROM pg_roles WHERE rolname=current_user").fetchone()==(True,)
    assert db.execute("SELECT current_setting('server_version_num')::int BETWEEN 190000 AND 199999").fetchone()==(True,)
    ext=db.execute("SELECT extname,extversion FROM pg_extension ORDER BY extname").fetchall()
    assert dict(ext).get("vector")=="1.0.0"
    assert db.execute("SELECT current_setting('server_version_num')::int").fetchone()==(190000,)
    template=tuple(r[0] for r in db.execute("SELECT nspname FROM pg_namespace WHERE NOT starts_with(nspname,'pg_') ORDER BY nspname"))
    assert set(template)=={"information_schema","public","studio_extensions"}
    assert not db.execute("SELECT 1 FROM pg_tables WHERE schemaname='public'").fetchone()
    settings=dict(db.execute("SELECT name,setting FROM pg_settings WHERE name IN ('server_version','max_connections','shared_buffers','max_locks_per_transaction','fsync','synchronous_commit','checkpoint_completion_target','max_wal_size')"))
    assert all(settings.get(k)==v for k,v in expected["fixture"].items() if k!="server_version"),settings
modules=[]
for f in sorted((repo/"tests").glob("test_*.py")):
    assert re.fullmatch(r"test_[A-Za-z0-9_]+",f.stem)
    modules.append(dict(name="tests."+f.stem,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),rtc="STUDIO_TEST_RTC" in f.read_text(),size=f.stat().st_size))
# Previous raw result files were lost in the cloud reset. Recovered measured
# top modules are prioritized, followed by file size only as a scheduling
# heuristic. No module or assertion is filtered by this ordering.
previous={"tests.test_event_replay_scale":775,"tests.test_agent_chat":618,"tests.test_channel_invite_sparse":613,"tests.test_pg_apps":439}
modules.sort(key=lambda m:(m["rtc"],-previous.get(m["name"],0),-m["size"],m["name"]))
assert modules==expected["modules"] and len(modules)==675
modules=[m for m in modules if m["name"]=="tests.test_org_standing"]
assert len(modules)==1
# CI-only diagnostic copy outside checked-out product tree, original test manifest exact.
source_path=repo/"tests/test_org_standing.py"
assert git("hash-object",str(source_path))=="002aa6087c475bdc08fb4034ed372a8c26e2e219"
original=source_path.read_text()
anchor="                print(f\"owner profile blocks: first {first.blocks}, steady {work.blocks}\")\n                return view,work.blocks"
replacement="                print(f\"owner profile blocks: first {first.blocks}, steady {work.blocks}\")\n                # Opt-in CI diagnostic: use exactly the plans already measured.\n                # Never re-explain or warm an additional statement.\n                if os.getenv(\"STUDIO_STANDING_PROFILE_PLANS\") == \"1\":\n                    from tests.native_pg_metrics import is_pure_read, plan_blocks\n                    def describe(node):\n                        keys=(\"Node Type\",\"Relation Name\",\"Index Name\",\"Actual Rows\",\n                              \"Actual Loops\",\"Rows Removed by Filter\",\"Rows Removed by Join Filter\",\n                              \"Shared Hit Blocks\",\"Shared Read Blocks\",\"Local Hit Blocks\",\n                              \"Local Read Blocks\",\"Temp Read Blocks\",\"Temp Written Blocks\",\n                              \"Index Cond\",\"Filter\",\"Join Filter\",\"Recheck Cond\",\"Heap Fetches\",\n                              \"Plan Rows\",\"Plan Width\",\"Sort Method\")\n                        item={k:node[k] for k in keys if k in node}\n                        item[\"children\"]=[describe(x) for x in node.get(\"Plans\",())]\n                        return item\n                    for phase, measured in ((\"first\",first),(\"steady\",work)):\n                        queries=[q for q in measured.statements if is_pure_read(q)]\n                        self.assertEqual(len(queries),len(measured.plans))\n                        self.assertEqual(sum(map(plan_blocks,measured.plans)),measured.blocks)\n                        for ordinal,(query,plan) in enumerate(zip(queries,measured.plans),1):\n                            print(\"STANDING_PROFILE_PLAN \"+json.dumps(\n                                dict(reopened=postgres,phase=phase,ordinal=ordinal,\n                                     total=measured.blocks,blocks=plan_blocks(plan),\n                                     sql=\" \".join(query.split()),plan=describe(plan)),\n                                sort_keys=True,default=str),flush=True)\n                return view,work.blocks"
assert original.count(anchor)==1
diag=out/"standing-diagnostic.py"
diag.write_text(original.replace(anchor,replacement,1))
print("STANDING_DIAGNOSTIC_SHA256 "+hashlib.sha256(diag.read_bytes()).hexdigest(),flush=True)

manifest=dict(head=head,tree=tree,python=sys.version,packages=sorted((d.metadata.get("Name",""),d.version) for d in distributions()),fixture=settings,extensions=ext,partition=a.partition,
              shards=a.shards,timeout=a.timeout,modules=modules)
(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("QUAL_MANIFEST "+json.dumps(manifest,separators=(",",":")),flush=True)
def admin():
    conn=psycopg.connect(admin_dsn,autocommit=True)
    assert conn.info.hostaddr=="127.0.0.1" and conn.info.dbname=="postgres"
    assert conn.execute("SELECT current_user").fetchone()==("studio_admin",)
    return conn
def ident(name):
    assert re.fullmatch(r"studio_test_shard_[a-f0-9]{24}",name)
    return sql.Identifier(name)
def create():
    name="studio_test_shard_"+uuid.uuid4().hex[:24]
    with admin() as db:
        db.execute(sql.SQL("CREATE DATABASE {} WITH TEMPLATE studio_fixture OWNER studio_app").format(ident(name)))
    return name
def drop(name):
    with admin() as db:
        row=db.execute("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=%s",(name,)).fetchone()
        if not row:return
        assert row==("studio_app",)
        deadline=time.monotonic()+30
        while db.execute("SELECT 1 FROM pg_stat_activity WHERE datname=%s",(name,)).fetchone():
            if time.monotonic()>deadline:raise RuntimeError("Disposable fixture still has sessions")
            time.sleep(.1)
        db.execute(sql.SQL("DROP DATABASE {}").format(ident(name)))
def local_dsn(name):
    ident(name)
    return make_conninfo(dsn,dbname=name)
def clean(name):
    deadline=time.monotonic()+20
    with admin() as db:
        while True:
            sessions=db.execute("SELECT backend_type,state FROM pg_stat_activity WHERE datname=%s",(name,)).fetchall()
            if not any(k!="autovacuum worker" for k,_ in sessions) or time.monotonic()>deadline:break
            time.sleep(.1)
    with psycopg.connect(local_dsn(name)) as db:
        schemas=tuple(r[0] for r in db.execute("SELECT nspname FROM pg_namespace WHERE NOT starts_with(nspname,'pg_') ORDER BY nspname"))
    return dict(added_schemas=sorted(set(schemas)-set(template)),missing_schemas=sorted(set(template)-set(schemas)),
                leftover_sessions=sum(k!="autovacuum worker" for k,_ in sessions))
safe=("PATH","HOME","USER","LOGNAME","LANG","LC_ALL","LC_CTYPE","TZ","TMPDIR","TMP","TEMP","VIRTUAL_ENV","LD_LIBRARY_PATH","SSL_CERT_FILE","SSL_CERT_DIR","NODE_PATH","PLAYWRIGHT_BROWSERS_PATH","XDG_CACHE_HOME","XDG_CONFIG_HOME")
def env(name): return dict({k:os.environ[k] for k in safe if k in os.environ}, STUDIO_TEST_PG_URL=local_dsn(name),STUDIO_PGVECTOR="1",STUDIO_TEST_RTC="1",PYTHONDONTWRITEBYTECODE="1",PYTHONUNBUFFERED="1")
RUN=re.compile(r"^Ran (\d+) tests? in ([0-9.]+)s\s*$",re.M)
FOOT=re.compile(r"^(OK|FAILED)(?: \(([^\n]*)\))?\s*$",re.M)
def parse(path,code,timeout):
    text=path.read_text(errors="replace")
    if timeout or code not in (0,1):return dict(ran=None,passed=None,failures=None,errors=None,skipped=None,footer=None)
    matches=list(RUN.finditer(text))
    if not matches:return dict(ran=None,passed=None,failures=None,errors=None,skipped=None,footer=None)
    run=matches[-1]; foot=FOOT.search(text,run.end())
    if not foot:return dict(ran=None,passed=None,failures=None,errors=None,skipped=None,footer=None)
    d=dict(failures=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0)
    for field in (foot.group(2) or "").split(", "):
        if field:
            k,v=field.split("=");d[k.replace(" ","_")]=int(v)
    n=int(run.group(1))
    return dict(ran=n,passed=n-sum(d.values()),footer=foot.group(0).strip(),**d)
stop=threading.Event();lock=threading.Lock();recycle_lock=threading.Lock()
Q=queue.Queue()
for m in modules:Q.put(m)
results=[];cleanup=[]
def terminate(child):
    if child.poll() is None:
        os.killpg(child.pid,signal.SIGTERM)
        try:child.wait(5)
        except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(10)
    try:os.killpg(child.pid,0)
    except ProcessLookupError:return False
    os.killpg(child.pid,signal.SIGTERM);time.sleep(.1)
    try:os.killpg(child.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    return True
def run(m,name):
    log=out/(m["name"][6:]+".log")
    loader="import faulthandler,os,sys,unittest,importlib.util; sys.path[0]=os.getcwd(); faulthandler.dump_traceback_later(180,repeat=True); os.environ['STUDIO_STANDING_PROFILE_PLANS']='1'; spec=importlib.util.spec_from_file_location(sys.argv[1],sys.argv[2]); mod=importlib.util.module_from_spec(spec); sys.modules[sys.argv[1]]=mod; spec.loader.exec_module(mod); unittest.main(module=mod,argv=['unittest','-v'])"
    start=time.monotonic(); timeout=False; cancel=False
    with log.open("wb") as f:
        child=subprocess.Popen([sys.executable,"-B","-W","error::RuntimeWarning","-c",loader,m["name"],str(diag)],cwd=repo,env=env(name),stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            while child.poll() is None:
                if stop.wait(.2):cancel=True;break
                if time.monotonic()-start>a.timeout:timeout=True;break
        finally:descendant=terminate(child)
    row=dict(module=m["name"],fixture_sha256=m["sha256"],shard=name,exit_code=child.returncode,timed_out=timeout,canceled=cancel,wall_seconds=round(time.monotonic()-start,3),log=log.name,log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),descendant_cleanup=descendant)
    row.update(parse(log,child.returncode,timeout or cancel))
    row.update(clean(name))
    row["cleanup_failure"]=bool(descendant or row["added_schemas"] or row["missing_schemas"] or row["leftover_sessions"])
    return row
def record(row):
    with lock:
        results.append(row)
        log=out/row["log"] if row.get("log") else None
        if log and log.is_file():
            data=log.read_bytes()
            for i in range(0,len(data),2048):
                print(f"QUAL_LOG {row['module']} {i//2048} {base64.b64encode(data[i:i+2048]).decode()}",flush=True)
        print("QUAL_RESULT "+json.dumps(row,separators=(",",":")),flush=True)
        with (out/"results.jsonl").open("a") as f:
            f.write(json.dumps(row)+"\n")
        print(json.dumps({k:row.get(k) for k in ("module","exit_code","ran","passed","failures","errors","skipped","cleanup_failure","timed_out","wall_seconds","runner_error")}),flush=True)
def lane():
    while not stop.is_set():
        try:m=Q.get_nowait()
        except queue.Empty:return
        name=None
        try:
            with recycle_lock:name=create()
            row=run(m,name)
        except Exception as e:
            row=dict(module=m["name"],fixture_sha256=m["sha256"],runner_error=repr(e),exit_code=None,cleanup_failure=True)
            log=out/(m["name"][6:]+".log")
            if log.is_file():row.update(log=log.name,log_sha256=hashlib.sha256(log.read_bytes()).hexdigest())
        finally:
            if name:
                try:
                    with recycle_lock:drop(name)
                except Exception as e:
                    row["cleanup_failure"]=True;row["drop_error"]=repr(e)
                    with lock:cleanup.append(repr(e))
        record(row)
start=time.monotonic()
with concurrent.futures.ThreadPoolExecutor(max_workers=a.shards) as pool:
    for f in [pool.submit(lane) for _ in range(a.shards)]:f.result()
if git("status","--porcelain"):cleanup.append("Source changed during qualification")
with admin() as db:
    leftover=db.execute("SELECT datname FROM pg_database WHERE starts_with(datname,'studio_test_shard_') ORDER BY datname").fetchall()
    if leftover:cleanup.append("Undropped test databases: "+repr(leftover))
counts={k:sum(r.get(k) or 0 for r in results) for k in ("ran","passed","failures","errors","skipped","expected_failures","unexpected_successes")}
red=[r["module"] for r in results if r.get("exit_code")!=0 or r.get("cleanup_failure") or not r.get("ran") or any(r.get(k) for k in ("failures","errors","skipped","expected_failures","unexpected_successes"))]
summary=dict(head=head,tree=tree,partition=a.partition,modules=len(results),expected=len(modules),counts=counts,red=red,cleanup=cleanup,wall_seconds=round(time.monotonic()-start,3))
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print("QUAL_SUMMARY "+json.dumps(summary,separators=(",",":")),flush=True)
sys.exit(0 if not red and not cleanup and len(results)==len(modules) else 1)

