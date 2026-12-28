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
        schemas={r[0] for r in db.execute("SELECT nspname FROM pg_namespace WHERE NOT starts_with(nspname,'pg_')")}
        temp=db.execute("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relpersistence='t' AND (starts_with(n.nspname,'pg_temp_') OR starts_with(n.nspname,'pg_toast_temp_'))").fetchone()[0]
        assert temp==0,temp
        others=db.execute("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid()").fetchone()[0]
        return schemas,others
before=db_state();assert before[1]==0,before
loader="""import unittest,sys,importlib.util,os
sys.path.insert(0,os.getcwd())
spec=importlib.util.spec_from_file_location('scratch',sys.argv[1]);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
suite=unittest.defaultTestLoader.loadTestsFromTestCase(mod.HistoricalHeadlineParity)
assert suite.countTestCases()==1
r=unittest.TextTestRunner(verbosity=2).run(suite)
assert r.testsRun==1 and r.wasSuccessful() and not r.skipped
"""
try:
    for variant in ("0","1"):
        if variant=="1":
            for f,raw in patches.items():f.write_bytes(raw)
            assert set(git("diff","--name-only").splitlines())=={p["path"] for p in overlay["patches"]}
        else:assert not git("status","--porcelain")
        print("HEADLINE_AB_VARIANT",variant,git("rev-parse","HEAD"),git("rev-parse","HEAD^{tree}"),flush=True)
        env=os.environ.copy();env["EXPECT_HEADLINE_SPLIT"]=variant
        t=time.monotonic()
        subprocess.run([sys.executable,"-B","-c",loader,str(work/"parity.py")],cwd=repo,env=env,check=True,timeout=1200)
        state=db_state();assert state==before,(variant,state,before)
        print("HEADLINE_AB_RESULT",variant,round(time.monotonic()-t,2),"PASS schema and session parity",flush=True)
finally:
    for f,raw in originals.items():f.write_bytes(raw)
    assert not git("status","--porcelain"),"Scratch overlay not restored"
print("HEADLINE_AB_CLEAN",flush=True)
