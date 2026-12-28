"""Scratch regression for R71 read-only peer reviewer path cache.

Place outside repository and run from exact R71 checkout with PYTHONPATH=$PWD.
Set EXPECTED_CACHE=0 for baseline, EXPECTED_CACHE=1 for exact anchored overlay.
Use only disposable loopback STUDIO_TEST_PG_URL. Never run against live data.
"""
from collections import Counter
import os
import subprocess
from unittest import TestCase, main
from unittest.mock import patch

from studio import agent_wasm, org_peer_access, org_peers, org_tool_review, org_store as store
from tests.borrowed_fixture import setup_fixture
from tests.independent_fixtures import current, place
from tests.test_agent_peer_tools import echo
from tests.test_peer_records import need, recipe, records
from tests.test_peer_tasks import Tasks

HEAD = "1ee4c33cec70d478eab7f86dabfd2f99eac0897d"
TREE = "f1076d1e604bfa039906dab34d656422a1d0a0e3"
OVERLAY = {"studio/org_peers.py","studio/org_peer_methods.py","studio/org_tool_review.py",
           "studio/pg_org.py","studio/pg_workspace.py"}

def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()

class ReviewerPathCache(TestCase):
    def test_read_snapshot_authoritative_paths(self):
        enabled = os.environ.get("EXPECTED_CACHE")
        self.assertIn(enabled, ("0","1"))
        self.assertEqual(git("rev-parse","HEAD"),HEAD)
        self.assertEqual(git("rev-parse","HEAD^{tree}"),TREE)
        self.assertEqual(set(git("diff","--name-only").splitlines()),
                         OVERLAY if enabled=="1" else set())
        self.assertTrue(os.getenv("STUDIO_TEST_PG_URL"))
        t=setup_fixture(self,Tasks())
        p=t.p
        dan,bob,cam,ada=[client.sync()["actor"] for client in (t.dan,t.bob,t.cam,t.ada)]
        roots=[]
        candidates={}
        artifact=echo()
        # Two distinct pending tools from each author: same-author repetition
        # plus independent managers. All source receipts are genuinely signed.
        for name,client in (("Dan",t.dan),("Bob",t.bob)):
            for i in range(2):
                root=t.post(t.ada,dict(need(),title=f"{name} cache control {i}"))
                roots.append(root)
                output=t.post(client,dict(recipe(root),format="tool",artifact=artifact))
                candidates[output]=(root,dan if name=="Dan" else bob)

        def project(db, *, stable=False):
            isolation=db.execute("SHOW transaction_isolation").fetchone()[0]
            self.assertEqual(isolation,"repeatable read" if stable else "read committed")
            if enabled=="1":
                self.assertEqual(db.repeatable_snapshot,stable)
            self.assertEqual(db.execute("SHOW transaction_read_only").fetchone()[0],
                             "off" if db.write else "on")
            scope=org_peer_access.Scope(db,p.now,"owner",owner=True,read_only=not db.write)
            with patch.object(agent_wasm,"run",side_effect=AssertionError("Read cannot invoke a tool")), \
                    patch.object(org_tool_review,"path",wraps=org_tool_review.path) as recorder:
                board=org_peers.Board(scope,opportunities=roots,task_order=True)
            counts=Counter(call.args[1] for call in recorder.call_args_list)
            result={k:dict(state=board.records[k]["state"],
                           awaiting=board.records[k].get("review",{}).get("awaiting"),
                           review=board.records[k].get("review"),
                           published=board.records[k].get("published"),
                           draft=k in board._drafts) for k in candidates if k in board.records}
            return result,counts

        def read():
            with store.database(p.path) as db:
                return project(db,stable=True)

        first,calls=read()
        self.assertEqual(set(first),set(candidates))
        for key,(_,actor) in candidates.items():
            self.assertEqual((first[key]["state"],first[key]["awaiting"],first[key]["draft"],
                              first[key]["published"]),("pending",cam if actor==dan else ada,True,False))
        self.assertEqual(calls,Counter({dan:1,bob:1}) if enabled=="1" else Counter({dan:2,bob:2}))
        # Another independent snapshot must consult fresh authority again.
        again,second_calls=read()
        self.assertEqual(again,first)
        self.assertEqual(second_calls,calls)

        # Writers must not cache routes. This read projection is deliberately
        # inside an ordinary write-enabled fixture transaction.
        with p.db() as db:
            writer,writer_calls=project(db)
        self.assertEqual(writer,first)
        self.assertEqual(writer_calls,Counter({dan:2,bob:2}))

        # A read-only flag is not sufficient: current-media and borrowed
        # read scopes deliberately retain READ COMMITTED semantics.
        with store.database(p.path,current_media=True) as db:
            current_media,media_calls=project(db)
        self.assertEqual(current_media,first)
        self.assertEqual(media_calls,Counter({dan:2,bob:2}))
        with p.path.pool.connection() as pg:
            pg.execute("SELECT 1")
            with store.database(p.path) as db:
                borrowed,borrowed_calls=project(db)
        self.assertEqual(borrowed,first)
        self.assertEqual(borrowed_calls,Counter({dan:2,bob:2}))
        # Portal checkout is explicitly repeatable-read/read-only, and can
        # use the same safe local optimization as an independent snapshot.
        with p.path.pool.portal_read():
            with store.database(p.path) as db:
                portal,portal_calls=project(db,stable=True)
        self.assertEqual(portal,first)
        self.assertEqual(portal_calls,calls)

        # Genuine reporting change, not a patched permission result. The
        # previous Dan review must not become valid for a new manager.
        chart=t.aster.placements()
        plan=current(chart["packet"])
        plan["Dan"]=place(plan["Dan"]["application"],plan["Ada"]["application"],
                          "engineering",role="Writer")
        t.aster.place(chart,dict(placements=list(plan.values())),operation="review-cache-move")
        moved,moved_calls=read()
        for key,(_,actor) in candidates.items():
            if actor==dan:
                # Owner can still read exact retained draft history; its
                # original route must not become an offer to Ada.
                if key in moved:
                    self.assertEqual(moved[key]["state"],"held")
                    self.assertIsNone(moved[key]["awaiting"])
            else:
                self.assertEqual(moved[key],first[key])
        self.assertEqual(moved_calls[bob],1 if enabled=="1" else 2)

        # The current new review is genuinely published under Dan's new
        # roster grant. Old pending route cannot be used to approve it.
        new_root=t.post(t.ada,dict(need(),title="After move cache control"))
        roots.append(new_root)
        new_output=t.post(t.dan,dict(recipe(new_root),format="tool",artifact=artifact))
        candidates[new_output]=(new_root,t.dan.sync()["actor"])
        fresh,fresh_calls=read()
        self.assertEqual((fresh[new_output]["state"],fresh[new_output]["awaiting"]),
                         ("pending",ada))
        self.assertGreaterEqual(fresh_calls[t.dan.sync()["actor"]],1)
        for key,(_,actor) in candidates.items():
            if key!=new_output and actor==dan and key in fresh:
                self.assertEqual(fresh[key]["state"],"held")
                self.assertIsNone(fresh[key]["awaiting"])
        print("ROUTE_CACHE_PARITY",enabled,dict(calls),dict(writer_calls),dict(moved_calls),
              dict(fresh_calls),dict(media_calls),dict(borrowed_calls),dict(portal_calls),flush=True)

if __name__=="__main__":
    main(verbosity=2)
