"""Isolated exact-tree native diagnostics, synthetic fixtures only."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
from psycopg.conninfo import conninfo_to_dict
p=argparse.ArgumentParser()
p.add_argument("--partition",required=True,choices=["fresh","same","cross","same-cluster","cross-cluster"])
p.add_argument("--expected",required=True)
a,_=p.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="fafdb5861ee364a10c732ac44dc564fa1ddef5dc"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="5ce2f799162d80a7356e9987370439a614fe85e6"
assert not git("status","--porcelain")
params=conninfo_to_dict(os.environ["STUDIO_TEST_PG_URL"])
assert params["host"]=="127.0.0.1" and params["dbname"]=="studio_fixture" and params["user"]=="studio_app"
assert sys.version_info[:3]==(3,14,11)
sys.path.insert(0,os.getcwd())
import psycopg
with psycopg.connect(os.environ["STUDIO_TEST_PG_URL"]) as db:
    assert db.info.hostaddr=="127.0.0.1" and db.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]==190000
print("DIAGNOSTIC_EXACT",a.partition,expected["head"],expected["tree"],flush=True)
for e in expected["patches"][a.partition]:
    path=pathlib.Path(e["path"])
    raw=path.read_bytes()
    sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    assert sha==e["preimage"],(path,sha)
    for before,after in e["changes"]:
        before,after=before.encode(),after.encode()
        assert raw.count(before)==1,path
        raw=raw.replace(before,after,1)
    assert hashlib.sha256(raw).hexdigest()==e["posthash"],path
    path.write_bytes(raw);print("DIAGNOSTIC_PATCH",path,sha,e["posthash"],flush=True)

import unittest, threading
from tests.test_peer_cpu_owner_scale import OwnerCPUInventory
from tests.native_pg_metrics import measure_reads, is_pure_read, plan_blocks

class Probe(OwnerCPUInventory):
    hold=False
    def fixture(self):
        self.mode=a.partition
        self.hold=self.mode!="fresh"
        self.phase=0
        if self.hold:
            from psycopg.conninfo import make_conninfo
            dsn=os.environ["STUDIO_TEST_PG_URL"]
            if self.mode.startswith("cross"):dsn=make_conninfo(dsn,dbname="postgres")
            self.reader=psycopg.connect(dsn)
            self.addCleanup(self.reader.close);self.addCleanup(self.reader.rollback)
            self.reader.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            held=self.reader.execute("SELECT pg_backend_pid(),current_database(),pg_current_xact_id()::text,pg_current_snapshot()::text").fetchone()
            assert held[2] and held[3]
            activity=self.reader.execute("SELECT backend_xid::text,backend_xmin::text FROM pg_stat_activity WHERE pid=pg_backend_pid()").fetchone()
            assert all(activity),activity
            print("CPU_HELD_ASSIGNED_XID",held,activity,flush=True)
        super().fixture()
        if self.hold:
            with self.i.db(True) as db:
                old=db.execute("SELECT reason FROM org_peer_cpu_grants WHERE id=%s",(self.active,)).fetchone()[0]
                db.execute("UPDATE org_peer_cpu_grants SET reason=%s WHERE id=%s",("Synthetic HOT candidate",self.active))
            with self.i.db(True) as db:
                db.execute("UPDATE org_peer_cpu_grants SET reason=%s WHERE id=%s",(old,self.active))
    def history(self):
        result=super().history()
        if self.mode.endswith("-cluster"):
            with self.i.db(True) as db:
                db.execute("CLUSTER org_peer_cpu_grants USING org_peer_cpu_grants_pkey")
                db.execute("ANALYZE org_peer_cpu_grants,org_peer_cpu_jobs")
        return result
    def release_snapshot(self):
        if self.hold:self.reader.rollback()
    def _observed_owner(self,label):
        from studio.pg_org import Database
        from unittest.mock import patch
        execute=Database.execute
        def observed(db,query,params=None):
            if isinstance(query,str) and query.startswith('EXPLAIN') and 'org_peer_cpu_grants' in query and ('UNION ALL' in query or 'JOIN LATERAL' in query):
                snap=execute(db,"SELECT pg_backend_pid(),pg_current_snapshot()::text").fetchone()
                flags=[tuple(r) for r in execute(db,"SELECT c.relname,i.indisvalid,i.indisready,i.indcheckxmin,i.xmin::text FROM pg_catalog.pg_index i JOIN pg_catalog.pg_class c ON c.oid=i.indexrelid WHERE i.indrelid='org_peer_cpu_grants'::regclass ORDER BY c.relname")]
                print('CPU_SAME_READER',label,tuple(snap),flags,flush=True)
            return execute(db,query,params)
        with patch.object(Database,'execute',observed),measure_reads() as work:packet=self.i.api()
        self.assertTrue(any('UNION ALL SELECT id FROM org_peer_cpu_grants' in q for q in work.statements))
        self.assertFalse(any(q.lstrip().upper().startswith(('INSERT ','UPDATE ','DELETE ','CREATE ','DROP ')) for q in work.statements))
        reads=[q for q in work.statements if is_pure_read(q)]
        self.assertEqual(len(reads),len(work.plans))
        with self.i.db() as db:
            flags=[tuple(r) for r in db.execute("""SELECT c.relname,i.indisvalid,i.indisready,i.indcheckxmin,i.xmin::text
                FROM pg_catalog.pg_index i JOIN pg_catalog.pg_class c ON c.oid=i.indexrelid
                WHERE c.relnamespace=to_regnamespace(quote_ident(current_schema()))
                AND c.relname IN ('org_peer_cpu_current_permissions','org_peer_cpu_actor') ORDER BY c.relname""")]
            snap=db.execute('SELECT pg_current_snapshot()::text').fetchone()[0]
        with self.i.db() as db:
            activity=[tuple(r) for r in db.execute("SELECT datname,state,backend_xid::text,backend_xmin::text FROM pg_stat_activity WHERE usename=current_user AND backend_xmin IS NOT NULL ORDER BY datname,state")]
        print('CPU_PROBE',label,'blocks',work.blocks,'flags',flags,'snapshot',snap,'activity',activity,flush=True)
        def nodes(plan):
            yield plan
            for child in plan.get('Plans',()):yield from nodes(child)
        for q,p in zip(reads,work.plans):
            if 'org_peer_cpu_grants' in q and ('UNION ALL' in q or 'JOIN LATERAL' in q) or plan_blocks(p)>100:
                row={'org_peer_cpu_grants','org_peer_cpu_jobs'}
                scans=[(n.get('Node Type'),n.get('Index Name'),n.get('Actual Loops'),n.get('Actual Rows'),n.get('Rows Removed by Filter'),n.get('Rows Removed by Index Recheck')) for n in nodes(p) if n.get('Relation Name') in row]
                print('CPU_PLAN',label,plan_blocks(p),scans,flush=True)
        return packet,work.blocks
    def owner(self):
        self.phase+=1
        names=('initial','current','drop-permissions','drop-both','rebuilt')
        label=names[self.phase-1]
        if self.hold and self.phase==5:
            self.assertTrue(self.reader.info.transaction_status.name=='INTRANS','Held XID released early')
            held,hw=self._observed_owner('rebuilt-held')
            self.assertEqual(held,self.current_packet)
            print('CPU_STRICT_HELD',hw,self.legacy_cost,hw<self.legacy_cost,flush=True)
            if self.mode.endswith('-cluster'):self.assertLess(hw,self.legacy_cost)
            self.release_snapshot()
            final,fw=self._observed_owner('rebuilt-released')
            self.assertEqual(final,held)
            self.actor_scopes(final,physical=True)
            print('CPU_HELD_COMPARISON',hw,fw,flush=True)
            return final,fw
        packet,blocks=self._observed_owner(label)
        if self.phase==2:self.current_packet=packet
        if self.phase==3:self.legacy_cost=blocks
        if self.phase==5:self.actor_scopes(packet,physical=True)
        return packet,blocks

NAME='test_owner_cpu_report_seeks_exact_recent_and_unexpired_grants'
suite=unittest.TestSuite([Probe(NAME)])
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
