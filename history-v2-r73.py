import hashlib,json,os,pathlib,subprocess,sys,time,psycopg
work=pathlib.Path(os.environ["CI_WORK"])
repo=work/"source"
def git(*args):return subprocess.check_output(["git",*args],cwd=repo,text=True).strip()
def oid(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
overlay=json.loads((work/"overlay.json").read_text())
expected=json.loads((work/"expected.json").read_text())
assert git("rev-parse","HEAD")==overlay["head"]==expected["head"]
assert git("rev-parse","HEAD^{tree}")==overlay["tree"]==expected["tree"]
assert not git("status","--porcelain")
actual={}
for f in (repo/"tests").glob("test_*.py"):
    raw=f.read_bytes()
    actual["tests."+f.stem]=(hashlib.sha256(raw).hexdigest(),len(raw))
wanted={m["name"]:(m["sha256"],m["size"]) for m in expected["modules"]}
assert actual==wanted and len(actual)==677
originals={}
patches={}
for p in overlay["patches"]:
    f=repo/p["path"];raw=f.read_bytes();assert oid(raw)==p["pre"]
    originals[f]=raw
    for a,b in p["repls"]:
        a,b=a.encode(),b.encode();assert raw.count(a)==1;raw=raw.replace(a,b,1)
    assert oid(raw)==p["post"] and len(raw)==p["bytes"]
    patches[f]=raw
def db_state():
    with psycopg.connect(os.environ["STUDIO_TEST_PG_URL"]) as db:
        deadline=time.monotonic()+20
        while True:
            others=db.execute("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND backend_type<>'autovacuum worker'").fetchone()[0]
            if not others or time.monotonic()>deadline:break
            db.commit();time.sleep(.1)
        schemas={r[0] for r in db.execute("SELECT nspname FROM pg_namespace WHERE NOT starts_with(nspname,'pg_')")}
        temp=db.execute("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relpersistence='t' AND (starts_with(n.nspname,'pg_temp_') OR starts_with(n.nspname,'pg_toast_temp_'))").fetchone()[0]
        assert temp==0,temp
        return schemas,others
before=db_state();assert before[1]==0,before
impacted=json.loads((work/"impacted.json").read_text())
assert impacted["head"]==overlay["head"] and impacted["tree"]==overlay["tree"]
assert sum(m["expected"] for m in impacted["modules"])==impacted["expected_count"]==218
assert all(wanted[m["name"]][0]==m["sha256"] for m in impacted["modules"])
part=os.environ["PARTITION"]
if part!="parity":
    assert part=="worklog"
    modules=[m for m in impacted["modules"] if m["name"]=="tests.test_worklog"]
    assert len(modules)==1 and modules[0]["expected"]==28
else:modules=[dict(name="parity",expected=1)]
loader="""import unittest,sys,os,importlib.util
if sys.argv[1]=='parity':
    sys.path.insert(0,os.getcwd())
    spec=importlib.util.spec_from_file_location('scratch',sys.argv[3]);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(mod.HistoricalHeadlineParity)
else:suite=unittest.defaultTestLoader.loadTestsFromName(sys.argv[1])
assert suite.countTestCases()==int(sys.argv[2]),(suite.countTestCases(),sys.argv)
r=unittest.TextTestRunner(verbosity=2).run(suite)
print("HISTORY_STOCK_RESULT",sys.argv[1],r.testsRun,len(r.failures),len(r.errors),len(r.skipped),flush=True)
assert r.testsRun==int(sys.argv[2]) and r.wasSuccessful() and not r.skipped
"""
try:
    for f,raw in patches.items():f.write_bytes(raw)
    assert set(git("diff","--name-only").splitlines())=={p["path"] for p in overlay["patches"]}
    for m in modules:
        t=time.monotonic();env=os.environ.copy();env["EXPECT_HEADLINE_SPLIT"]="1"
        subprocess.run([sys.executable,"-B","-c",loader,m["name"],str(m["expected"]),str(work/"parity.py")],cwd=repo,env=env,check=True,timeout=1200)
        state=db_state();assert state==before,(m["name"],state,before)
        print("HISTORY_STOCK_CLEAN",m["name"],round(time.monotonic()-t,2),flush=True)
finally:
    for f,raw in originals.items():f.write_bytes(raw)
    assert not git("status","--porcelain"),"Scratch overlay not restored"
print("HISTORY_STOCK_ALL_CLEAN",part,flush=True)
