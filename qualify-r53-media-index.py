"""Isolated exact-tree native diagnostics, synthetic fixtures only."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
from psycopg.conninfo import conninfo_to_dict
p=argparse.ArgumentParser()
p.add_argument("--partition",required=True,choices=["media"])
p.add_argument("--expected",required=True)
a,_=p.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="9df68366073fdbaf6d05e33681086d88a8ba81dc"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="7963b494ce36fddd6582d70c970c797920e99b3d"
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
def tests(*names):
    subprocess.run([sys.executable,"-B","-m","unittest","-v",*names],check=True)
if a.partition=="media":
    from base64 import b64encode
    from statistics import median
    from time import perf_counter_ns
    from uuid import uuid4
    from studio import cloud_media as m
    from tests.pg_fixture import pg_pool
    from tests.native_pg_metrics import plan_blocks
    from tests.test_arrival_media import JPEG
    payload=b'\x89PNG\r\n\x1a\n'+b'fixture'
    encoded=lambda b:b64encode(b).decode('ascii')
    usage_sql="SELECT coalesce(sum(size+octet_length(preview)),0) FROM studio_media WHERE size>0 AND (event_id IS NOT NULL OR created>=now()-interval '1 day')"
    expiry_sql="DELETE FROM studio_media WHERE event_id IS NULL AND created < now()-interval '1 day'"
    with pg_pool(shared=True) as pool:
        with pool.connection() as pg:
            assert str(pg.execute('SHOW server_version_num').fetchone()[0]).startswith('19')
            m.install(pg)
            for event,age in [(100,'2 days'),(None,'0 days'),(None,'2 days')]:
                pg.execute("INSERT INTO studio_media(id,mime,size,preview,event_id,position,created) VALUES(%s,'image/png',%s,%s,%s,0,now()-%s::interval)",(uuid4(),len(payload),JPEG,event,age))
        expected=2*(len(payload)+len(JPEG)); prev=0
        for n in (0,1000,12000,100000):
            with pool.connection() as pg:
                if n>prev:
                    pg.execute("INSERT INTO studio_media(id,mime,size,preview,event_id,position) SELECT md5('tombstone:'||i)::uuid,'image/png',0,''::bytea,1000000+i,0 FROM generate_series(%s::integer,%s::integer) i",(prev+1,n))
                pg.execute('ANALYZE studio_media')
                assert m.usage(pg)['bytes']==expected
            prev=n; times=[]; plans=[]
            for i in range(8):
                with pool.connection() as pg:
                    with pg.transaction(force_rollback=True):
                        for label,query in [('usage',usage_sql),('expiry',expiry_sql)]:
                            report=pg.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+query).fetchone()[0][0]
                            plans.append((label,plan_blocks(report['Plan']),report['Plan']))
                with pool.connection() as pg:
                    with pg.transaction(force_rollback=True):
                        key=str(uuid4()); fields=dict(id=key,part=0,data=encoded(payload),preview=encoded(JPEG),mime='image/png',size=len(payload))
                        start=perf_counter_ns(); assert m.transfer(None,pg,fields,upload=True)=={'ok':True}; times.append((perf_counter_ns()-start)/1e6)
                        assert m.usage(pg)['bytes']==expected+len(payload)+len(JPEG)
                        assert pg.execute("SELECT count(*) FROM studio_media WHERE event_id IS NULL AND created<now()-interval '1 day'").fetchone()[0]==0
                        assert m.transfer(None,pg,fields,upload=True)=={'ok':True}
                        assert m.usage(pg)['bytes']==expected+len(payload)+len(JPEG)
                        m.bind(pg,[key],200); m.remove(pg,dict(id=key,event_id=200,confirm=True))
                        assert m.usage(pg)['bytes']==expected
                        assert pg.execute('SELECT size,event_id,position FROM studio_media WHERE id=%s',(key,)).fetchone()==(0,200,0)
            print('MEDIA_SCALE',n,'ms median',median(times[1:]),'samples',times,'blocks',[(k,median([b for l,b,_ in plans if l==k])) for k in ('usage','expiry')],flush=True)
            for label,_,plan in plans[-2:]: print('MEDIA_PLAN',n,label,plan,flush=True)
            with pool.connection() as pg:
                assert m.usage(pg)['bytes']==expected
                assert pg.execute('SELECT count(*) FROM studio_media WHERE size=0').fetchone()[0]==n
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from time import perf_counter
        def concurrent(stage):
            workers=4; trials=50; barrier=Barrier(workers)
            def worker(_):
                barrier.wait(); latencies=[]
                for i in range(trials):
                    fields=dict(id=str(uuid4()),part=0,mime='image/png',size=len(payload),data=encoded(payload),preview=encoded(JPEG))
                    t=perf_counter()
                    with pool.connection() as pg:
                        with pg.transaction(force_rollback=True):
                            assert m.transfer(None,pg,fields,upload=True)=={'ok':True}
                    latencies.append((perf_counter()-t)*1000)
                return latencies
            start=perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as threads:
                lat=[v for batch in threads.map(worker,range(workers)) for v in batch]
            elapsed=perf_counter()-start
            print('MEDIA_LOCK',stage,workers*trials/elapsed,'ops/s','p50',median(lat),'p95',sorted(lat)[int(.95*len(lat))-1],flush=True)
            with pool.connection() as pg:
                assert m.usage(pg)['bytes']==expected
                assert pg.execute('SELECT count(*) FROM studio_media WHERE size=0').fetchone()[0]==100000
                for label,query in [('usage',usage_sql),('expiry',expiry_sql)]:
                    with pg.transaction(force_rollback=True):
                        plan=pg.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+query).fetchone()[0][0]['Plan']
                        print('MEDIA_LOCK_PLAN',stage,label,plan_blocks(plan),plan,flush=True)
        concurrent('indexed')
        with pool.connection() as pg:
            pg.execute('DROP INDEX studio_media_live_reservations')
            pg.execute('ANALYZE studio_media')
        concurrent('no-index')
        with pool.connection() as pg:
            m.install(pg);pg.execute('ANALYZE studio_media')
        concurrent('restored')
    tests("tests.test_arrival_media")
