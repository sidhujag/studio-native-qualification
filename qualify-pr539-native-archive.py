"""Synthetic signed manager CPU report plan parity; no product source edits."""
import argparse, json, os, pathlib, subprocess, sys
from psycopg.conninfo import conninfo_to_dict
parser=argparse.ArgumentParser()
parser.add_argument("--partition",required=True)
parser.add_argument("--expected",required=True)
a,_=parser.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="870e10bca1d8cc4afb0ebb6cb93df9021fe56b61"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="aaac5026332c74893c429ae0f3f64635cc0e06e4"
assert not git("status","--porcelain")
params=conninfo_to_dict(os.environ["STUDIO_TEST_PG_URL"])
assert params["host"]=="127.0.0.1" and params["dbname"]=="studio_fixture" and params["user"]=="studio_app"
assert sys.version_info[:3]==(3,14,11)
sys.path.insert(0,os.getcwd())
import psycopg
with psycopg.connect(os.environ["STUDIO_TEST_PG_URL"]) as db:
    assert db.info.hostaddr=="127.0.0.1" and db.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]==190000
print("PUBLISHED_EXACT",a.partition,expected["head"],expected["tree"],flush=True)

import unittest,contextlib
import tests.native_pg_metrics as m
from tests.test_agent_chat import Channels
original=m.measure_reads
labels=iter(("baseline","large","indexless","restored"))
@contextlib.contextmanager
def traced():
    with original() as work: yield work
    print("ARCHIVE_PIN_BLOCKS",next(labels),work.blocks,flush=True)
m.measure_reads=traced
first=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([Channels("test_native_archive_pin_seeks_only_current_admin_marker")]))
m.measure_reads=original
suite=unittest.TestSuite([Channels("test_native_archived_pending_question_needs_explicit_restore_and_fresh_source")])
suite.addTests(unittest.defaultTestLoader.loadTestsFromName("tests.test_org_groups"))
suite.addTests(unittest.defaultTestLoader.loadTestsFromName("tests.test_arrival_mail"))
second=unittest.TextTestRunner(verbosity=2).run(suite)
assert not git("status","--porcelain")
raise SystemExit(not(first.wasSuccessful() and second.wasSuccessful()))
