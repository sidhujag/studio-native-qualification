"""Qualification-only actual PostgreSQL navigation comparison."""
from unittest import TestCase
from statistics import median

from studio import org_chat, org_conversations as rail, org_store as store
from tests import seeded_roster
from tests.native_pg_metrics import measure_reads, plan_blocks, is_pure_read
from tests.native_signed_checks import assert_read_only

# One reverse seek on the existing (thread,event_id) history index per real DM.
_BACKWARD = """WITH RECURSIVE heads(thread,event_id) AS (
    (SELECT thread,event_id FROM org_chat_log WHERE thread>='dm:' AND thread<'dm;'
     ORDER BY thread DESC,event_id DESC LIMIT 1)
    UNION ALL
    SELECT next.thread,next.event_id FROM heads h
    CROSS JOIN LATERAL (SELECT l.thread,l.event_id FROM org_chat_log l
        WHERE l.thread<h.thread AND l.thread>='dm:'
        ORDER BY l.thread DESC,l.event_id DESC LIMIT 1) next
)
SELECT m.id FROM heads h JOIN org_members m ON m.id=substr(h.thread,4) AND m.active=1
JOIN org_events e ON e.id=h.event_id
ORDER BY e.created_at DESC,e.id DESC LIMIT %s"""
_BASELINE = """SELECT m.id FROM org_members m
        JOIN org_events e ON e.id=(
            SELECT max(l.event_id) FROM org_chat_log l WHERE l.thread='dm:'||m.id)
        WHERE m.active=1 ORDER BY e.created_at DESC,e.id DESC LIMIT %s"""
_LATERAL = """SELECT m.id FROM org_members m
CROSS JOIN LATERAL (SELECT event_id FROM org_chat_log
    WHERE thread='dm:'||m.id ORDER BY event_id DESC LIMIT 1) l
JOIN org_events e ON e.id=l.event_id
WHERE m.active=1 ORDER BY e.created_at DESC,e.id DESC LIMIT %s"""



def _work(plan):
    n = plan.get("Actual Loops",0) * sum(plan.get(k,0) for k in (
        "Actual Rows","Rows Removed by Filter","Rows Removed by Join Filter","Rows Removed by Index Recheck")) if (
            "Scan" in plan["Node Type"] or "Join" in plan["Node Type"]) else 0
    return n + sum(_work(child) for child in plan.get("Plans",()))


class RecentContactsNativeComparison(TestCase):
    now=1800000000

    def _read(self,path,size,shape,repeat):
        with store.database(path) as db:
            with measure_reads() as old:
                page = rail.page(db)
            assert_read_only(old.statements)
            queries={"old":_BASELINE,"lateral":_LATERAL,"backward":_BACKWARD}
            for name,query in queries.items():
                self.assertTrue(is_pure_read(query),name)
                self.assertEqual([r[0] for r in db.execute(query,(rail._SIZE,))],page["recent"],name)
            count=db.execute("SELECT count(*) FROM org_members WHERE active=1").fetchone()[0]
            dm=db.execute("SELECT count(DISTINCT thread) FROM org_chat_log WHERE thread>='dm:' AND thread<'dm;'").fetchone()[0]
            samples={name:[] for name in queries}
            order=list(queries)
            # Rotate each variant through every execution position. This is an
            # interleaved warm local workload, not a cold-latency guarantee.
            for turn in range(9):
                for name in order[turn%3:]+order[:turn%3]:
                    report=db.execute("EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) "+queries[name],
                                      (rail._SIZE,)).fetchone()[0][0]
                    samples[name].append((report["Execution Time"],plan_blocks(report["Plan"])))
            print("RECENT_CONTACTS_TIMING",size,shape,repeat,"active",count,"dm",dm,
                  "rows",len(page["recent"]),{name:{"first":values[0],"median_ms":median(v[0] for v in values),
                      "min_ms":min(v[0] for v in values),"max_ms":max(v[0] for v in values),
                      "median_blocks":median(v[1] for v in values),"samples":values}
                      for name,values in samples.items()},flush=True)
            self.assertNotIn("scale-retired",page["recent"])
            self.assertNotIn("community",page["recent"])
            self.assertNotIn("developers",page["recent"])
            self.assertEqual(page["recent"][0],"scale-0")

    def test_sparse_and_dense_matched_recent_contacts(self):
        # Genuine current event/DM log writes (no provider, no external service).
        for size in (10,100,1000):
            with self.subTest(size=size):
                path=seeded_roster.init(self,self.now)
                with store.database(path,write=True) as db:
                    actors=[f"scale-{i}" for i in range(size)]
                    db.executemany("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,
                        personality,interests,created_at) VALUES(%s,'coordinator','studio','staff',%s,
                        'Research','Global','','',%s)""",((a,a,self.now) for a in [*actors,"scale-retired"]))
                    # Sparse has three active links (first one wins by timestamp
                    # despite later event IDs), plus retired, pair, group and Trash.
                    for a in actors[:3]:
                        store.event(db,self.now,a,"owner","Private report","Synthetic body")
                    e=store.event(db,self.now+100,"owner","message","Private","Synthetic body",peer="scale-0")
                    store.event(db,self.now+200,"scale-retired","owner","Private","Synthetic body")
                    db.execute("UPDATE org_members SET active=0,retired_at=%s WHERE id='scale-retired'",(self.now,))
                    store.event(db,self.now+300,"community","handoff","Pair","Synthetic body",peer="marketing")
                    group=org_chat.change(db,self.now,dict(action="create_group",title="Synthetic group",
                        members=["engineering","marketing"]))["group_id"]
                    org_chat.post(db,self.now+300,dict(group_id=group,revision=1,body="Synthetic group body"),
                        actor="engineering",answer=True)
                    trash=store.event(db,self.now+400,"developers","owner","Private","Synthetic body")
                    db.execute("UPDATE org_chat_log SET thread='trash:'||thread WHERE event_id=%s",(trash,))
                    # Current latest ID, not greatest older timestamp.
                    store.event(db,self.now+150,"scale-1","owner","Earlier ID high time","Synthetic body")
                    store.event(db,self.now-1,"scale-1","owner","Newest ID older time","Synthetic body")
                self._read(path,size,"sparse","fresh")
                with store.database(path,write=True) as db:
                    for table in ("org_members","org_chat_log","org_events"):
                        db.execute("ANALYZE "+table)
                self._read(path,size,"sparse","analyzed")
                with store.database(path,write=True) as db:
                    for a in actors[3:]:
                        store.event(db,self.now,a,"owner","Private report","Synthetic body")
                self._read(path,size,"dense","fresh")
                with store.database(path,write=True) as db:
                    for table in ("org_members","org_chat_log","org_events"):
                        db.execute("ANALYZE "+table)
                self._read(path,size,"dense","analyzed")
                if size==1000:
                    with store.database(path,write=True) as db:
                        db.execute("""INSERT INTO org_events(member_id,kind,title,body,created_at)
                            SELECT 'scale-0','owner','Scale measurement history','Synthetic body',%s
                            FROM generate_series(1,6000)""",(self.now-100,))
                        db.execute("""INSERT INTO org_chat_log(event_id,thread)
                            SELECT id,'dm:scale-0' FROM org_events
                            WHERE member_id='scale-0' AND title='Scale measurement history' ORDER BY id""")
                        store.event(db,self.now+100,"owner","message","Current final contact","Synthetic body",peer="scale-0")
                        for table in ("org_members","org_chat_log","org_events"):
                            db.execute("ANALYZE "+table)
                    self._read(path,size,"dense_history","analyzed")
