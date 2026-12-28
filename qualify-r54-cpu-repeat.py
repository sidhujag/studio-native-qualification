"""Isolated exact-tree native diagnostics, synthetic fixtures only."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
from psycopg.conninfo import conninfo_to_dict
p=argparse.ArgumentParser()
p.add_argument("--partition",required=True,choices=["repeat","held"])
p.add_argument("--expected",required=True)
a,_=p.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="4b1a1acb273e09830925d145cddd7b37397b526e"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="f49fd02c88b003a07e7cb07753671a5d401fe233"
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
        super().fixture()
        self.phase=0
        if not self.hold:return
        pool=self.i.path.pool
        self.ready=threading.Event();self.stop=threading.Event();self.errors=[];self.reader_info=[]
        def old_snapshot():
            try:
                with pool.connection() as pg:
                    pg.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
                    snap=pg.execute('SELECT pg_backend_pid(),pg_current_snapshot()::text').fetchone()
                    locks=pg.execute("""SELECT mode FROM pg_locks WHERE pid=pg_backend_pid() AND granted
                        AND relation=to_regclass('org_peer_cpu_grants')""").fetchall()
                    if locks:raise AssertionError(f'Unexpected grant locks: {locks}')
                    self.reader_info.append(tuple(snap));self.ready.set()
                    if not self.stop.wait(180):raise TimeoutError('Old snapshot experiment timeout')
            except BaseException as exc:
                self.errors.append(exc);self.ready.set()
        self.reader=threading.Thread(target=old_snapshot,name='synthetic-old-cpu-snapshot',daemon=True)
        self.reader.start();self.addCleanup(self.release_snapshot)
        self.assertTrue(self.ready.wait(15));self.assertFalse(self.errors,self.errors)
        self.assertTrue(self.reader.is_alive());print('CPU_HELD_SNAPSHOT',self.reader_info,flush=True)
        with self.i.db(True) as db:
            old=db.execute('SELECT reason FROM org_peer_cpu_grants WHERE id=%s',(self.active,)).fetchone()[0]
            changed='Synthetic HOT-candidate reason'
            self.assertNotEqual(changed,old)
            db.execute('UPDATE org_peer_cpu_grants SET reason=%s WHERE id=%s',(changed,self.active))
        with self.i.db(True) as db:
            self.assertEqual(db.execute('SELECT reason FROM org_peer_cpu_grants WHERE id=%s',(self.active,)).fetchone()[0],changed)
            db.execute('UPDATE org_peer_cpu_grants SET reason=%s WHERE id=%s',(old,self.active))
        with self.i.db() as db:
            self.assertEqual(db.execute('SELECT reason FROM org_peer_cpu_grants WHERE id=%s',(self.active,)).fetchone()[0],old)
    def release_snapshot(self):
        if not hasattr(self,'reader'):return
        self.stop.set();self.reader.join(15)
        self.assertFalse(self.reader.is_alive(),'Old snapshot did not release')
        self.assertFalse(self.errors,self.errors)
    def _observed_owner(self,label):
        with measure_reads() as work:packet=self.i.api()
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
        print('CPU_PROBE',label,'blocks',work.blocks,'flags',flags,'snapshot',snap,flush=True)
        def nodes(plan):
            yield plan
            for child in plan.get('Plans',()):yield from nodes(child)
        for q,p in zip(reads,work.plans):
            if 'org_peer_cpu_grants' in q and ('UNION ALL' in q or 'JOIN LATERAL' in q):
                row={'org_peer_cpu_grants','org_peer_cpu_jobs'}
                scans=[(n.get('Node Type'),n.get('Index Name'),n.get('Actual Loops'),n.get('Actual Rows'),n.get('Rows Removed by Filter'),n.get('Rows Removed by Index Recheck')) for n in nodes(p) if n.get('Relation Name') in row]
                print('CPU_PLAN',label,plan_blocks(p),scans,flush=True)
        return packet,work.blocks
    def owner(self):
        self.phase+=1
        names=('initial','current','drop-permissions','drop-both','rebuilt')
        label=names[self.phase-1]
        if self.hold and self.phase==5:
            self.assertTrue(self.reader.is_alive(),'Held snapshot released early')
            held,hw=self._observed_owner('rebuilt-held')
            self.assertEqual(held,self.current_packet)
            self.release_snapshot()
            final,fw=self._observed_owner('rebuilt-released')
            self.assertEqual(final,held)
            self.actor_scopes(final,physical=True)
            print('CPU_HELD_COMPARISON',hw,fw,flush=True)
            return final,fw
        packet,blocks=self._observed_owner(label)
        if self.phase==2:self.current_packet=packet
        if self.phase==5:self.actor_scopes(packet,physical=True)
        return packet,blocks

class HeldProbe(Probe):hold=True
NAME='test_owner_cpu_report_seeks_exact_recent_and_unexpired_grants'
suite=unittest.TestSuite([Probe(NAME) for _ in range(3)] if a.partition=='repeat' else [HeldProbe(NAME)])
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
