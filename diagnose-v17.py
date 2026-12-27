"""Read-only diagnostic runner for two exact V17 synthetic test witnesses.
No product source patches. Both original test methods and deadlines run unchanged.
"""
import argparse, asyncio, contextlib, inspect, json, os, pathlib, subprocess, sys, unittest
import psycopg
from psycopg.conninfo import conninfo_to_dict
from unittest.mock import patch
sys.path.insert(0,os.getcwd())
p=argparse.ArgumentParser()
p.add_argument("--partition",required=True,choices=["2","rtc"])
p.add_argument("--shards")
p.add_argument("--timeout")
p.add_argument("--expected",required=True)
p.add_argument("--output",required=True)
a=p.parse_args()
m=json.loads(pathlib.Path(a.expected).read_text())
def git(*args):return subprocess.check_output(["git",*args],text=True).strip()
assert (git("rev-parse","HEAD"),git("rev-parse","HEAD^{tree}"))==(m["head"],m["tree"])==("fa0fb335109510e794302a861268796acf07c741","3b9b38db2e4dd658ad9ab9c2640d23365d75a373")
assert not git("status","--porcelain")
dsn=os.environ["STUDIO_TEST_PG_URL"]
d=conninfo_to_dict(dsn)
assert d["host"]=="127.0.0.1" and d["user"]=="studio_app" and d["dbname"]=="studio_fixture"
with psycopg.connect(dsn) as db:
    assert db.execute("SELECT current_setting('server_version_num')::int,current_user").fetchone()==(190000,"studio_app")
    assert db.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()==("1.0.0",)
print("DIAG_PIN",m["head"],m["tree"],flush=True)
if a.partition=="2":
    import tests.test_peer_hosts as fixture
    original=fixture.measure_reads
    @contextlib.contextmanager
    def observed():
        with original() as work:
            yield work
        print("DIAG_PLAN "+json.dumps(dict(blocks=work.blocks,statements=work.statements,plans=work.plans),default=str,separators=(",",":")),flush=True)
    with patch.object(fixture,"measure_reads",observed):
        suite=unittest.defaultTestLoader.loadTestsFromName("tests.test_peer_hosts.Host.test_queue_candidates_ignore_retired_keys_and_superseded_placements")
        result=unittest.TextTestRunner(verbosity=2).run(suite)
else:
    import tests.test_agent_anam_transport as fixture
    original=fixture.until
    def task_state(task):
        if not isinstance(task,asyncio.Task):return None
        return dict(done=task.done(),cancelled=task.cancelled(),exception=type(task.exception()).__name__ if task.done() and not task.cancelled() and task.exception() else None,
                    stack=[(f.f_code.co_name,f.f_lineno) for f in task.get_stack(limit=8)])
    async def observed(predicate,*args,**kwargs):
        try:
            return await original(predicate,*args,**kwargs)
        except TimeoutError:
            nonlocals=inspect.getclosurevars(predicate).nonlocals
            f=nonlocals.get("self")
            if f is not None:
                live=getattr(f,"live",None)
                print("DIAG_RTC "+json.dumps(dict(requests=len(getattr(f,"requests",[])),changed=nonlocals.get("changed"),snapshots=len(nonlocals.get("snapshots",[])),
                    turn=getattr(live,"turn",None),reply=task_state(getattr(live,"reply",None)),pump=task_state(getattr(f,"pump",None)),calls=list(getattr(live,"calls",{}) or {}),
                    tasks=[dict(name=t.get_name(),state=task_state(t)) for t in asyncio.all_tasks()]),default=str,separators=(",",":")),flush=True)
            raise
    with patch.object(fixture,"until",observed):
        names=["tests.test_agent_anam_transport."+k+".test_joint_renderer_context_and_recall_withdrawn_during_observer" for k in ("SignedMedia","PostgresSignedUtterance")]
        suite=unittest.defaultTestLoader.loadTestsFromNames(names)
        result=unittest.TextTestRunner(verbosity=2).run(suite)
assert not git("status","--porcelain")
assert result.testsRun==(1 if a.partition=="2" else 2) and not result.skipped
raise SystemExit(0 if result.wasSuccessful() else 1)
