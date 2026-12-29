"""Synthetic signed manager CPU report plan parity; no product source edits."""
import argparse, json, os, pathlib, subprocess, sys
from psycopg.conninfo import conninfo_to_dict
parser=argparse.ArgumentParser()
parser.add_argument("--partition",required=True)
parser.add_argument("--expected",required=True)
a,_=parser.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="b482d59704cc0cf276379cc832e11e6dc6c304f9"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="9f56889a699ccc4dbd9d8f947d88d28f513f55b1"
assert not git("status","--porcelain")
params=conninfo_to_dict(os.environ["STUDIO_TEST_PG_URL"])
assert params["host"]=="127.0.0.1" and params["dbname"]=="studio_fixture" and params["user"]=="studio_app"
assert sys.version_info[:3]==(3,14,11)
sys.path.insert(0,os.getcwd())
import psycopg
with psycopg.connect(os.environ["STUDIO_TEST_PG_URL"]) as db:
    assert db.info.hostaddr=="127.0.0.1" and db.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]==190000
print("DIAGNOSTIC_EXACT",a.partition,expected["head"],expected["tree"],flush=True)

import shutil,unittest
files=[{"path":"studio/agent_recall.py","pre":"3cb46ea00fb025b930c59ed33dc7fca7443f1c21","post":"532df303609039026bce77bb8b7a84998ac695e2","candidate":"candidate-recall.py"},{"path":"tests/test_agent_recall.py","pre":"6715d716a5251a5cbb6e93ca4a5159d6cfe577dd","post":"844b2bc5e6513c9337697676feb354a690fcce64","candidate":"candidate-test.py"}]
for f in files:
    assert git("hash-object",f["path"])==f["pre"]
    shutil.copyfile(pathlib.Path(a.expected).parent/f["candidate"],f["path"])
    assert git("hash-object",f["path"])==f["post"]
assert sorted(git("diff","--name-only").splitlines())==sorted(x["path"] for x in files)
print("RECALL_BATCH_EXACT_OVERLAY",flush=True)
from tests.test_agent_recall import Recall
suite=unittest.TestSuite([Recall("test_exact_selected_practice_pages_share_one_ancestry_read"),Recall("test_explicit_memory_open_reuses_each_current_source")])
out=unittest.TextTestRunner(verbosity=2).run(suite)
for f in files:assert git("hash-object",f["path"])==f["post"]
raise SystemExit(not out.wasSuccessful())
