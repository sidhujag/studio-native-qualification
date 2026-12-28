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
        # Same bounded cleanup semantics as original native qualification:
        # autovacuum is not a fixture session; wait for backend disconnect.
        until=time.monotonic()+20
        while True:
            others=db.execute("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND backend_type<>'autovacuum worker'").fetchone()[0]
            if not others or time.monotonic()>until:break
            db.commit();time.sleep(.1)
        return schemas,others
before=db_state();assert before[1]==0,before
# Every stock module is a fresh interpreter; never combine unrelated fixtures.
modules=["tests.test_peer_tasks","tests.test_peer_placement","tests.test_team_board","tests.test_peer_review","tests.test_peer_records","tests.test_org_standing","tests.test_agent_peer_tools","tests.test_native_pg_workspace","tests.test_peer_signoffs","tests.test_peer_review_updates","tests.test_peer_review_queue_scale","tests.test_team_board_case_scale","tests.test_team_board_index","tests.test_team_board_api","tests.test_peer_review_dependency_updates","tests.test_team_board_scale","tests.test_pg_workspace"]
assert all(m in wanted for m in modules)
# Peer tasks43/43 already completed with strict clean schema in original run.
# Requalify peer_placement onward, where the immediate session check stopped.
partition=int(os.environ["PARTITION"].removeprefix("cache"));assert 0<=partition<4
modules=modules[1:][partition::4]
print("CACHE_STOCK_PARTITION",partition,modules,flush=True)
loader="""import unittest,sys
suite=unittest.defaultTestLoader.loadTestsFromName(sys.argv[1])
r=unittest.TextTestRunner(verbosity=2).run(suite)
print("NATIVE_CACHE_STOCK_RESULT",sys.argv[1],r.testsRun,len(r.failures),len(r.errors),len(r.skipped),flush=True)
assert r.testsRun and r.wasSuccessful() and not r.skipped
"""
try:
    for f,raw in patches.items():f.write_bytes(raw)
    assert set(git("diff","--name-only").splitlines())=={p["path"] for p in overlay["patches"]}
    for module in modules:
        t=time.monotonic()
        subprocess.run([sys.executable,"-B","-c",loader,module],cwd=repo,env=os.environ.copy(),check=True,timeout=1200)
        state=db_state();assert state==before,(module,state,before)
        print("CACHE_STOCK_CLEAN",module,round(time.monotonic()-t,2),flush=True)
finally:
    for f,raw in originals.items():f.write_bytes(raw)
    assert not git("status","--porcelain"),"Scratch overlay not restored"
print("CACHE_STOCK_ALL_CLEAN",flush=True)
