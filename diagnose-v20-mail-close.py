"""Read-only diagnostic runner for two exact V20 synthetic test witnesses.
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
assert (git("rev-parse","HEAD"),git("rev-parse","HEAD^{tree}"))==(m["head"],m["tree"])==("7dd7246c70ccb64f80bc0e804d123b0d198335d8","60e8483b6d2d53ccee4004eb6aa6f6eac6fb0c25")
assert not git("status","--porcelain")
dsn=os.environ["STUDIO_TEST_PG_URL"]
d=conninfo_to_dict(dsn)
assert d["host"]=="127.0.0.1" and d["user"]=="studio_app" and d["dbname"]=="studio_fixture"
with psycopg.connect(dsn) as db:
    assert db.execute("SELECT current_setting('server_version_num')::int,current_user").fetchone()==(190000,"studio_app")
    assert db.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()==("1.0.0",)
print("DIAG_PIN",m["head"],m["tree"],flush=True)
import faulthandler, threading, signal
from starlette.testclient import TestClient
original=TestClient.__exit__
def observed(self,*args):
    loop=self.portal.call(asyncio.get_running_loop) if self.portal else None
    stopped=threading.Event()
    def inspect_tasks():
        if stopped.is_set():return
        data=[]
        for t in asyncio.all_tasks(loop):
            stack=[(pathlib.Path(f.f_code.co_filename).name,f.f_code.co_name,f.f_lineno) for f in t.get_stack(limit=12)]
            data.append(dict(name=t.get_name(),done=t.done(),cancelled=t.cancelled(),stack=stack))
        print("MAIL_CLOSE_TASKS "+json.dumps(data,separators=(",",":")),flush=True)
    def monitor():
        while not stopped.wait(20):
            if loop and not loop.is_closed():
                try:loop.call_soon_threadsafe(inspect_tasks)
                except RuntimeError:return
    monitor_thread=threading.Thread(target=monitor,daemon=True)
    monitor_thread.start()
    try:return original(self,*args)
    finally:stopped.set()
faulthandler.dump_traceback_later(180,repeat=True)
signal.alarm(1200)
try:
    with patch.object(TestClient,"__exit__",observed):
        suite=unittest.defaultTestLoader.loadTestsFromName("tests.test_agent_mail_quota")
        result=unittest.TextTestRunner(verbosity=2).run(suite)
finally:
    signal.alarm(0)
    faulthandler.cancel_dump_traceback_later()
assert not git("status","--porcelain")
assert result.testsRun==20 and not result.skipped
raise SystemExit(0 if result.wasSuccessful() else 1)
