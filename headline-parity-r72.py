"""Scratch R72 headline historical parity/proof, no live data.

Run from exact pinned Studio checkout via PYTHONPATH=$PWD, with disposable PG19.
The baseline function is extracted from the immutable exact Git HEAD source and
executed against the same fixture/transaction as the implementation under test.
Set EXPECT_HEADLINE_SPLIT=0 baseline, 1 only for controlled active-first overlay.
"""
import ast
from collections import Counter
import json
import os
import subprocess
from unittest import TestCase, main
from unittest.mock import patch

from studio import cloud_view, org_peers, org_store as store, org_worklog
from studio.agent_store import encode
from studio.org_agent_library import title_key
from tests.borrowed_fixture import setup_fixture
from tests.independent_fixtures import current, place
from tests.native_pg_metrics import advance_fixture_identity, measure_reads
from tests.test_peer_records import need, recipe, evidence
from tests.test_peer_tasks import Tasks

HEAD="135f1632c9d5be307b3c3822c8e72a34937a730d"
TREE="4a1d9f886fbb66f8705db69e79d1c7edac296a50"
ARCHIVE_COUNT=12000

def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()

def exact_baseline():
    source=git("show","HEAD:studio/org_worklog.py")
    module=ast.parse(source)
    fn=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=="headlines")
    namespace=vars(org_worklog).copy()
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"immutable_r72_headlines","exec"),namespace)
    return namespace["headlines"]

def insert_many(db,table,rows):
    rows=list(rows)
    columns=list(rows[0])
    assert all(list(row)==columns for row in rows)
    db.executemany("INSERT INTO "+table+"("+",".join('"'+k+'"' for k in columns)+") VALUES("
        +",".join("%s" for _ in columns)+")",[tuple(row.values()) for row in rows])

class HistoricalHeadlineParity(TestCase):
    def test_signed_current_and_inactive_fallback(self):
        self.assertEqual(git("rev-parse","HEAD"),HEAD)
        self.assertEqual(git("rev-parse","HEAD^{tree}"),TREE)
        self.assertTrue(os.getenv("STUDIO_TEST_PG_URL"))
        split=os.environ.get("EXPECT_HEADLINE_SPLIT","0")
        self.assertIn(split,("0","1"))
        baseline=exact_baseline()
        t=setup_fixture(self,Tasks())
        p=t.p
        dan,bob,cam,ada=[c.sync()["actor"] for c in (t.dan,t.bob,t.cam,t.ada)]

        def create(title,client=None,**fields):
            t.key=t.post(client or t.ada,dict(need(),title=title,**fields))
            return t.key
        def close(root,client=None):
            t.key=root
            client=client or t.ada
            client.close(root,grant=client.sync()["grant"],operation=f"archive-close-{root}")

        # Capture candidate roots without overriding Board or any receipt
        # implementation. Every paired function executes against one snapshot.
        def project(db,fn,physical=False):
            roots=[]
            actual=org_peers.Board
            def observed(*args,**kw):
                selected=kw.get("opportunities")
                if selected is not None:
                    roots.extend(selected)
                return actual(*args,**kw)
            with patch.object(org_peers,"Board",observed):
                if physical:
                    with measure_reads() as report:
                        result=fn(db,p.now)
                    number=(report.blocks,len(report.statements))
                else:
                    result=fn(db,p.now)
                    number=None
            return result,roots,number

        def paired(physical=False,reverse=False,db=None):
            if db is None:
                with store.database(p.path) as snapshot:
                    self.assertEqual(snapshot.execute("SHOW transaction_read_only").fetchone()[0],"on")
                    return paired(physical,reverse,snapshot)
            old,new=(None,None)
            if reverse:
                new=project(db,org_worklog.headlines,physical)
                old=project(db,baseline,physical)
            else:
                old=project(db,baseline,physical)
                new=project(db,org_worklog.headlines,physical)
            self.assertEqual(old[0],new[0])
            return old,new

        def current_keys():
            old,new=paired()
            return new[0]
        def assignment(actor,key,active,state):
            row=current_keys()[actor]
            self.assertEqual((row["key"],row["active"],row["state"]),(f"peer:{key}",active,state))
            return row

        # Genuine signed closed, output-only fallback; no task-log approval
        # yet, so it has the immutable contribution stream.
        closed_fallback=create("Closed output-only fallback")
        t.post(t.bob,recipe(closed_fallback))
        close(closed_fallback)
        assignment(bob,closed_fallback,False,"submitted")
        with store.database(p.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM org_peer_task_events WHERE target=%s",
                                        (closed_fallback,)).fetchone()[0],0)
            self.assertEqual(db.execute("SELECT count(*) FROM org_peer_claims WHERE entry=%s",
                                        (closed_fallback,)).fetchone()[0],0)
            self.assertEqual(db.execute("SELECT count(*) FROM org_peer_entries WHERE target=%s AND kind='contribution'",
                                        (closed_fallback,)).fetchone()[0],1)
        old,new=paired()
        self.assertIn(closed_fallback,old[1])
        self.assertIn(closed_fallback,new[1])

        # A newer open, approved receipt shares the same timestamp with the
        # older closed output. Incomparable streams use the higher root ID.
        # Naive open-first then closed iteration would incorrectly pick old.
        open_inactive=create("Open approved same-second fallback")
        t.post(t.bob,recipe(open_inactive))
        t.act(t.ada,"approve",t.bob)
        before=assignment(bob,open_inactive,False,"approved")
        self.assertEqual(before["at"],p.now)
        # Reverse the root creation order in a separate pair. Same-second
        # roots can prefer a closed root without letting it displace active work.
        tie_open=create("Another open approved same-second fallback")
        t.post(t.bob,recipe(tie_open))
        t.act(t.ada,"approve",t.bob)
        tie_closed=create("Newer closed output-only tie")
        t.post(t.bob,recipe(tie_closed))
        close(tie_closed)
        assignment(bob,tie_closed,False,"submitted")

        # Current active separate actor, genuine transferred assignment,
        # then current claims without any task log. A different receipt
        # stream cannot displace an active item with inactive history.
        active=create("Current active Dan")
        t.act(t.dan,"volunteer")
        t.act(t.dan,"update",body="Current signed work.")
        assignment(dan,active,True,"working")
        transferred=create("Transfer control")
        t.act(t.dan,"volunteer")
        t.act(t.dan,"transfer",t.cam)
        t.act(t.cam,"accept")
        assignment(cam,transferred,True,"working")
        claim1=create("First claim only",exclusive=True)
        claim2=create("Second claim only",exclusive=True)
        for key in (claim2,claim1):
            t.cam.claim(key,grant=t.cam.sync()["grant"],operation=f"claim-only-{key}")
        self.assertEqual(assignment(cam,claim2,True,"claimed")["at"],p.now)
        with store.database(p.path) as db:
            for key in (claim1,claim2):
                self.assertEqual(db.execute("SELECT count(*) FROM org_peer_task_events WHERE target=%s",(key,)).fetchone()[0],0)
                self.assertEqual(db.execute("SELECT count(*) FROM org_peer_entries WHERE target=%s AND kind='contribution'",(key,)).fetchone()[0],0)
                self.assertEqual(db.execute("SELECT count(*) FROM org_peer_claims WHERE entry=%s",(key,)).fetchone()[0],1)
        old,new=paired()
        self.assertTrue({claim1,claim2}.issubset(old[1]))
        self.assertTrue({claim1,claim2}.issubset(new[1]))

        # Genuine claim-only Bob branch: expiry cannot displace his inactive
        # fallback. Signed close deletes the reservation. The retained stale
        # reservation below is an explicit synthetic adverse read sentinel,
        # not a claim that this shape survives an ordinary signed close.
        stale_claim=create("Expired claim-only fallback sentinel",exclusive=True)
        t.bob.claim(stale_claim,grant=t.bob.sync()["grant"],operation="stale-claim-proof",seconds=1)
        assignment(bob,stale_claim,True,"claimed")
        with store.database(p.path) as db:
            stale_row=dict(db.execute("SELECT * FROM org_peer_claims WHERE entry=%s",(stale_claim,)).fetchone())
        p.now+=2
        assignment(bob,tie_closed,False,"submitted")
        close(stale_claim)
        with p.db() as db:
            self.assertFalse(db.execute("SELECT 1 FROM org_peer_claims WHERE entry=%s",(stale_claim,)).fetchone())
            self.assertEqual(db.execute("SELECT state FROM org_peer_entries WHERE id=%s",(stale_claim,)).fetchone()[0],"closed")
            self.assertLess(stale_row["until"],p.now)
            insert_many(db,"org_peer_claims",[stale_row])
            self.assertEqual(db.execute("SELECT count(*) FROM org_peer_task_events WHERE target=%s",(stale_claim,)).fetchone()[0],0)
            self.assertEqual(db.execute("SELECT count(*) FROM org_peer_entries WHERE target=%s AND kind='contribution'",(stale_claim,)).fetchone()[0],0)
        # Raw claim union alone admits this closed candidate for Bob, who
        # lacks current active work, but Board cannot manufacture a claimant.
        old,new=paired()
        self.assertIn(stale_claim,old[1])
        self.assertIn(stale_claim,new[1])
        assignment(bob,tie_closed,False,"submitted")

        # Current active output still wins over closed roots, with exact
        # replaced and contrary evidence. Withdrawal can remove it.
        output_root=create("Active output with replacement")
        original=t.post(t.dan,recipe(output_root))
        replacement=t.post(t.dan,dict(recipe(output_root),replaces=original))
        t.post(t.bob,evidence(replacement,"fail","Independent contrary result"))
        assignment(dan,output_root,True,"submitted")
        t.dan.withdraw(replacement,grant=t.dan.sync()["grant"],
                       operation="withdraw-headline-replacement",reason="Withdraw fixture.")
        assignment(dan,active,True,"working")

        # One actual closed root contains both covered active Dan and Bob,
        # who needs an inactive fallback. Skipping this whole root based on
        # Dan would lose Bob and/or the complete receipt order.
        mixed=create("Closed mixed-member receipt fallback")
        t.act(t.dan,"volunteer")
        t.act(t.bob,"volunteer")
        t.act(t.dan,"submit")
        dan_approval=t.act(t.ada,"approve",t.dan)
        t.act(t.bob,"submit")
        bob_approval=t.act(t.ada,"approve",t.bob)
        close(mixed)
        assignment(dan,active,True,"working")
        assignment(bob,mixed,False,"approved")
        def mixed_receipts():
            with store.database(p.path) as db:
                detail=org_worklog.View(db,p.now,"owner").read(dict(item=f"peer:{mixed}"))
                from studio import org_peer_access
                scope=org_peer_access.Scope(db,p.now,"owner",owner=True,read_only=True)
                branch=org_peers.Board(scope,opportunities=[mixed],task_order=True)
                self.assertEqual(branch.task_receipts[mixed,dan],("task",dan_approval["id"]))
                self.assertEqual(branch.task_receipts[mixed,bob],("task",bob_approval["id"]))
                self.assertEqual({c["member"]:c["state"] for c in detail["commitments"]},
                                 {dan:"approved",bob:"approved"})
                return detail
        mixed_before=mixed_receipts()
        old,new=paired()
        self.assertIn(mixed,old[1])
        self.assertIn(mixed,new[1])

        # Genuine signed closure supplies the historical synthetic template.
        archive_root=create("Archive template Dan")
        t.act(t.dan,"volunteer")
        close(archive_root)
        assignment(dan,active,True,"working")
        with p.db() as db:
            root=dict(db.execute("SELECT * FROM org_peer_entries WHERE id=%s",(archive_root,)).fetchone())
            event=dict(db.execute("SELECT * FROM org_peer_task_events WHERE target=%s AND step='volunteer'",
                                  (archive_root,)).fetchone())
            self.assertEqual(root["state"],"closed")
            self.assertEqual((event["actor"],event["member"],event["output"],event["submission"]),(dan,"",0,0))
            event.pop("id")
        stable=current_keys()
        with p.db() as db:
            base,=db.execute("SELECT max(id) FROM org_peer_entries").fetchone()
            keys=list(range(base+1,base+ARCHIVE_COUNT+1))
            old=p.now-2*store.DAY
            insert_many(db,"org_peer_entries",(dict(root,id=k,created=old,changed=old,
                details=encode(dict(json.loads(root["details"]),title=f"Archive proof {k}")),
                title_key=title_key(f"Archive proof {k}")) for k in keys))
            insert_many(db,"org_peer_task_events",(dict(event,target=k,through=k,at=old) for k in keys))
            advance_fixture_identity(db,"org_peer_entries")
            db.execute("ANALYZE org_peer_entries,org_peer_task_events")
        # Exact same packet. Capture both call orders to avoid interpreting
        # cache warming as a physical improvement.
        archive=set(keys)
        for reverse in (False,True):
            old,new=paired(physical=True,reverse=reverse)
            self.assertEqual(new[0],stable)
            self.assertTrue(archive.issubset(old[1]))
            self.assertEqual(len(archive.intersection(new[1])),0 if split=="1" else ARCHIVE_COUNT)
            self.assertTrue({tie_closed,closed_fallback,stale_claim,mixed}.issubset(new[1]))
            self.assertEqual(mixed_receipts(),mixed_before)
            print("HISTORY_HEADLINE_PARITY",split,reverse,
                  dict(baseline_roots=len(set(old[1])),candidate_roots=len(set(new[1])),
                       baseline_blocks=old[2][0],candidate_blocks=new[2][0],
                       baseline_statements=old[2][1],candidate_statements=new[2][1]),flush=True)
        # Measure the actual uninstrumented projection in the same transaction,
        # alternating order and requiring exact packet equality every sample.
        import statistics
        from time import perf_counter
        timings={"baseline":[],"candidate":[]}
        with store.database(p.path) as db:
            for i in range(6):
                for name,fn in ((("baseline",baseline),("candidate",org_worklog.headlines)) if i%2==0 else (("candidate",org_worklog.headlines),("baseline",baseline))):
                    started=perf_counter();actual=fn(db,p.now);elapsed=(perf_counter()-started)*1000
                    self.assertEqual(actual,stable)
                    timings[name].append(round(elapsed,3))
        print("HISTORY_HEADLINE_TIME",split,json.dumps({k:dict(samples=v,median=statistics.median(v),p95=max(v)) for k,v in timings.items()}),flush=True)
        # Snapshot authority, not merely read-only flag, enables the split.
        # Both modes intentionally stay on original path, with archive present.
        with p.db() as db:
            old,new=paired(db=db)
            self.assertTrue(archive.issubset(new[1]))
        with store.database(p.path,current_media=True) as db:
            old,new=paired(db=db)
            self.assertEqual(db.execute("SHOW transaction_isolation").fetchone()[0],"read committed")
            self.assertTrue(archive.issubset(new[1]))
        with p.path.pool.connection() as pg:
            pg.execute("SELECT 1")
            with store.database(p.path) as db:
                old,new=paired(db=db)
                self.assertTrue(archive.issubset(new[1]))

        # Genuine current seat move; old work cannot become current merely
        # because the previous author ID is present. Compare exact fallback
        # behavior both before and after new signed activity.
        chart=t.aster.placements()
        plan=current(chart["packet"])
        plan["Dan"]=place(plan["Dan"]["application"],plan["Ada"]["application"],
                          "engineering",role="Writer")
        t.aster.place(chart,dict(placements=list(plan.values())),operation="headline-proof-move")
        moved=current_keys()
        self.assertFalse(moved.get(dan,{}).get("active",False))
        newcomer=create("Current post-move signed assignment")
        t.act(t.dan,"volunteer")
        assignment(t.dan.sync()["actor"],newcomer,True,"working")
        roster=cloud_view.snapshot(p.service.swarm,p.now,owner=True)
        public=cloud_view.snapshot(p.service.swarm,p.now,owner=False)
        exact=current_keys()
        self.assertEqual({m["id"]:m["assignment"] for m in roster["members"] if "assignment" in m},
                         {k:v for k,v in exact.items() if k in {m["id"] for m in roster["members"]}})
        self.assertTrue(all("assignment" not in m for m in public["members"]))
        print("HISTORY_HEADLINE_SIGNED_CONTROLS",split,"PASS",flush=True)

if __name__=="__main__":
    main(verbosity=2)
