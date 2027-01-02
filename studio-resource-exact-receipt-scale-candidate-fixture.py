"""Native exact signed shared-resource receipt scale, no external work."""
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch
from studio import org_peer_access as seats, org_peer_resources as resources
from tests.test_peer_review import Review
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import measure_reads

class ExactResourceReceiptScale(TestCase):
    def test_current_signed_receipt_inspection_restriction_and_replay(self):
        f=setup_fixture(self,Review())
        p=f.p
        previous=0
        def seed(scale):
            nonlocal previous
            # A legal fixed-depth, bounded-fanout unrelated independent team.
            # No new jobs, tools, permissions or actor activity are invented.
            with p.db() as db:
                for i in range(previous,scale):
                    ident=f"resource-receipt-unrelated-{i}"
                    parent=f.outsider if i<8 else f"resource-receipt-unrelated-{(i-8)//8}"
                    rank="manager" if i<63 else "staff"
                    db.execute("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,
                        personality,interests,active,created_at) VALUES(%s,%s,'community',%s,%s,'Reviewer','Global','','',1,1)""",
                        (ident,parent,rank,f"Unrelated receipt reviewer {i}"))
                    key=sha256(ident.encode()).hexdigest()
                    db.execute("""INSERT INTO org_arrivals(batch,state,member,reference,invite_hash,expires,identity,public_key)
                        VALUES(%s,'placed',%s,%s,'old',1,%s,%s)""",(p.batch,ident,ident,key[:32],key))
                self.assertFalse(db.execute("""SELECT parent_id FROM org_members WHERE active=1 AND parent_id IS NOT NULL
                    GROUP BY parent_id HAVING count(*)>16""").fetchall())
                self.assertFalse(db.execute("""SELECT m.id FROM org_members m JOIN org_members p ON p.id=m.parent_id
                    WHERE m.active=1 AND m.id LIKE 'resource-receipt-unrelated-%%' AND
                    (p.active<>1 OR p.rank NOT IN ('coordinator','manager') OR (p.rank<>'coordinator' AND p.sector<>m.sector))""").fetchall())
                db.execute("ANALYZE org_members,org_arrivals,org_reading,org_peer_positions")
            previous=scale

        first={}
        def observed(label,scale,fn):
            projections=[]
            original=seats._roster_projection
            def projected(db,actors=None):
                result=original(db,actors)
                projections.append((None if actors is None else len(set(actors)),len(result[0])))
                return result
            with measure_reads() as work,patch.object(seats,"_roster_projection",side_effect=projected):
                result=fn()
            print("RESOURCE_RECEIPT_SCOPE",scale,label,projections,work.blocks,flush=True)
            self.assertTrue(projections)
            self.assertTrue(all(count==3 and rows==3 for count,rows in projections),(scale,label,projections))
            self.assertEqual(len(projections),2 if label=="signed-supervisor-restrict" else 1,(scale,label,projections))
            if scale==0:first[label]=work.blocks
            else:self.assertLessEqual(work.blocks,first[label]+100,(scale,label,first[label],work.blocks))
            return result,projections,work.blocks

        def owner_inspect(event):
            with p.db() as db:return resources.inspect(db,p.now,None,event)
        def owner_restore(event,op):
            with p.db() as db:
                return resources.restrict(db,None,p.now,event,op,"Reviewed original exact receipt",restore=True)

        for scale in (0,64,256,512):
            if scale:seed(scale)
            use=f.search("Check one exact reference for review")
            event=use["use"]
            old,_,_=observed("owner-inspect",scale,lambda:owner_inspect(event))
            root,_,_=observed("signed-root-inspect",scale,lambda:f.send(f.founder,"inspect",id=event))
            manager,_,_=observed("signed-supervisor-inspect",scale,lambda:f.send(f.manager,"inspect",id=event))
            self.assertEqual((root,manager),(old,old))
            self.assertEqual(manager["actor"],f.actor)
            self.assertEqual(manager["resource"],"knowledge")
            self.assertTrue(manager["allowed"])
            self.assertFalse(manager["blocked"])
            self.assertNotIn("Unrelated query text",manager["summary"])
            for c in (f.member,f.other):
                with self.assertRaises(ValueError):f.send(c,"inspect",id=event)
                with self.assertRaises(ValueError):f.send(c,"restrict",id=event,operation=f"unauthorized-{scale}",reason="Not authorized")
            op=f"restrict-receipt-scope-{scale}"
            def restrict():return f.send(f.manager,"restrict",id=event,operation=op,reason="Recheck exact current use")
            decision,_,_=observed("signed-supervisor-restrict",scale,restrict)
            self.assertEqual(decision["event"],event)
            self.assertEqual(decision["action"],"restrict")
            replay,_,_=observed("signed-supervisor-replay",scale,restrict)
            self.assertEqual(replay,decision)
            blocked=f.send(f.manager,"inspect",id=event)
            self.assertTrue(blocked["blocked"])
            self.assertFalse(blocked["allowed"])
            self.assertEqual(blocked["reason"],"Recheck exact current use")
            self.assertEqual(blocked,owner_inspect(event))
            self.assertNotIn("knowledge",f.send(f.member,"catalog")["resources"])
            with p.db() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM org_peer_rulings WHERE event=%s AND action='restrict'",(event,)).fetchone()[0],1)
            restored,_,_=observed("owner-restore",scale,lambda:owner_restore(event,f"restore-receipt-scope-{scale}"))
            self.assertEqual(restored["event"],event)
            self.assertEqual(restored["action"],"restore")
            past=owner_inspect(event)
            self.assertFalse(past["blocked"])
            self.assertFalse(past["allowed"])
            self.assertEqual(past["result_digest"],old["result_digest"])
            self.assertIn("knowledge",f.send(f.member,"catalog")["resources"])
