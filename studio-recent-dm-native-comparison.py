"""Qualification-only actual PostgreSQL navigation comparison."""
from unittest import TestCase

from studio import org_chat, org_conversations as rail, org_store as store
from tests import seeded_roster
from tests.native_pg_metrics import measure_reads, plan_blocks, is_pure_read
from tests.native_signed_checks import assert_read_only

# Existing C-collated history index and exact latest event ID, no new state.
_ALTERNATE = """WITH RECURSIVE threads(thread) AS (
    SELECT min(thread) FROM org_chat_log WHERE thread>='dm:' AND thread<'dm;'
    UNION ALL
    SELECT (SELECT min(l.thread) FROM org_chat_log l
            WHERE l.thread>t.thread AND l.thread<'dm;')
    FROM threads t WHERE t.thread IS NOT NULL
)
SELECT m.id FROM threads t JOIN org_members m ON m.id=substr(t.thread,4) AND m.active=1
CROSS JOIN LATERAL (SELECT event_id FROM org_chat_log
    WHERE thread=t.thread ORDER BY event_id DESC LIMIT 1) l
CROSS JOIN LATERAL (SELECT id,created_at FROM org_events WHERE id=l.event_id LIMIT 1) e
ORDER BY e.created_at DESC,e.id DESC LIMIT %s"""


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
            with measure_reads() as new:
                result = [r[0] for r in db.execute(_ALTERNATE,(rail._SIZE,))]
            assert_read_only(old.statements)
            assert_read_only(new.statements)
            self.assertEqual(result,page["recent"])
            self.assertEqual(len(new.plans),1)
            source = [p for sql,p in zip((q for q in old.statements if is_pure_read(q)),old.plans)
                if "SELECT m.id FROM org_members m" in sql and "SELECT max(l.event_id)" in sql]
            self.assertEqual(len(source),1)
            count=db.execute("SELECT count(*) FROM org_members WHERE active=1").fetchone()[0]
            dm=db.execute("SELECT count(DISTINCT thread) FROM org_chat_log WHERE thread>='dm:' AND thread<'dm;'").fetchone()[0]
            print("RECENT_CONTACTS_NATIVE",size,shape,repeat,"active",count,"dm",dm,
                  "rows",len(result),"old",plan_blocks(source[0]),_work(source[0]),
                  "alternate",new.blocks,_work(new.plans[0]),"full_page",old.blocks,flush=True)
            self.assertNotIn("scale-retired",result)
            self.assertNotIn("community",result) # unrelated pair only
            self.assertNotIn("developers",result) # latest direct moved to Trash
            self.assertEqual(result[0],"scale-0")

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
