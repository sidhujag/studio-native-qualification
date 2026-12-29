"""Synthetic signed manager CPU report plan parity; no product source edits."""
import argparse, json, os, pathlib, subprocess, sys
from psycopg.conninfo import conninfo_to_dict
parser=argparse.ArgumentParser()
parser.add_argument("--partition",required=True)
parser.add_argument("--expected",required=True)
a,_=parser.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="760e8ec4280b7a4dfe63cb1fc9710108e3e1411d"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="71bb25f5ab0b33af9ff20ca61f4e0e8bfcf18af5"
assert not git("status","--porcelain")
params=conninfo_to_dict(os.environ["STUDIO_TEST_PG_URL"])
assert params["host"]=="127.0.0.1" and params["dbname"]=="studio_fixture" and params["user"]=="studio_app"
assert sys.version_info[:3]==(3,14,11)
sys.path.insert(0,os.getcwd())
import psycopg
with psycopg.connect(os.environ["STUDIO_TEST_PG_URL"]) as db:
    assert db.info.hostaddr=="127.0.0.1" and db.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]==190000
print("DIAGNOSTIC_EXACT",a.partition,expected["head"],expected["tree"],flush=True)
from unittest.mock import patch
from tests.test_peer_cpu_owner_scale import OwnerCPUInventory
from tests.native_pg_metrics import plan_blocks
from studio import org_peer_compute as cpu
from studio.pg_org import Database

NEW='''WITH bindings AS (SELECT key,value FROM jsonb_each_text(%(bindings)s::jsonb)), recent AS (
 SELECT p.id FROM bindings b CROSS JOIN LATERAL (
  SELECT id FROM org_peer_cpu_grants WHERE (actor,id) >= (b.key,(-9223372036854775807-1)::bigint) AND (actor,id) <= (b.key,9223372036854775807::bigint) AND binding=b.value ORDER BY actor DESC,id DESC LIMIT 64) p
 ORDER BY p.id DESC LIMIT 64)
 SELECT * FROM org_peer_cpu_grants WHERE id IN (
 SELECT id FROM recent UNION ALL SELECT g.id FROM bindings b JOIN org_peer_cpu_grants g
 ON g.actor=b.key AND g.binding=b.value WHERE g.expires>%(now)s AND g.revoked=0) ORDER BY id DESC'''

def run(f, label):
    signed=f.manager.overview()
    with f.i.db() as db:
        assert db.execute('SHOW transaction_read_only').fetchone()[0]=='on'
        print(label,db.execute('SHOW server_version').fetchone()[0],flush=True)
        view=cpu._View(db,f.i.now,f.i.service.config.deployment)
        orig=Database.execute; stats=[]
        def ex(mode):
            def execute(d,q,p=None):
                if isinstance(q,str) and q.startswith('WITH visible AS (') and 'org_peer_cpu_grants g' in q:
                    if mode=='new': q=NEW
                    plan=orig(d,'EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+q,p).fetchone()[0][0]['Plan']
                    stats.append((mode,plan_blocks(plan),plan))
                return orig(d,q,p)
            return execute
        with patch.object(Database,'execute',ex('old')): old=cpu._report(view,'coordinator')
        with patch.object(Database,'execute',ex('new')): new=cpu._report(view,'coordinator')
        assert old==new==signed,(len(old['grants']),len(new['grants']),len(signed['grants']))
        assert len(stats)==2,stats
        def show(p,level=0):
            print(' '*level,*(p.get(k) for k in ('Node Type','Relation Name','Index Name','Actual Rows','Actual Loops','Rows Removed by Filter')),plan_blocks(p),flush=True)
            for s in p.get('Plans',[]):show(s,level+1)
        for mode,n,plan in stats: print('CPU_MANAGER_PLAN',label,mode,n,len(old['grants']),flush=True);show(plan)

f=OwnerCPUInventory()
try:
    f.fixture(); run(f,'small'); f.history(); run(f,'24k')
finally:f.doCleanups()
assert not git("status","--porcelain")
print("CPU_MANAGER_PARITY_PASS",flush=True)
