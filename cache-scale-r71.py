"""Scratch-only isolated PG19 read scaling; run from checkout R70 via unittest.

Copy to /tmp (or an isolated qualification overlay) and invoke:
  PYTHONPATH="$PWD" python -B /tmp/studio_r70_tool_scale.py
Requires STUDIO_TEST_PG_URL to be the disposable literal-loopback fixture.
No production mutation, provider invocation, or new product assertions.
"""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from math import ceil
import os
import re
import statistics
import subprocess
from time import perf_counter
from unittest import TestCase, main
from unittest.mock import patch

from studio import agent_wasm, cloud_view, org_peer_access, org_peers
from studio import org_team_board, org_worklog, org_work_state, org_store as store
from studio.agent_store import encode, digest
from studio.org_agent_library import title_key
from studio.pg_org import Database
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import (advance_fixture_identity, index_exists,
                                     is_pure_read, plan_blocks)
from tests.test_agent_peer_tools import echo
from tests.test_peer_records import need, recipe, records, evidence
from tests.test_peer_signoffs import CASES
from tests.test_peer_tasks import Tasks

HEAD = "1ee4c33cec70d478eab7f86dabfd2f99eac0897d"
TREE = "f1076d1e604bfa039906dab34d656422a1d0a0e3"
RUNS = 5

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

def require_pin():
    assert git("rev-parse", "HEAD") == HEAD
    assert git("rev-parse", "HEAD^{tree}") == TREE
    assert set(git("diff","--name-only").splitlines()) == ({"studio/org_peers.py","studio/org_peer_methods.py","studio/org_tool_review.py","studio/pg_org.py","studio/pg_workspace.py"} if os.environ["EXPECTED_CACHE"]=="1" else set())
    assert os.getenv("STUDIO_TEST_PG_URL"), "Require disposable PG fixture"

def shape(query):
    return re.sub(r"\s+", " ", query.strip())

@contextmanager
def observed():
    """Explain only fixture pure reads, including native streamed SELECTs.
    Timing is measured separately without this observer.
    """
    original, stream = Database.execute, Database.stream
    rows = Counter()
    physical = Counter()
    explained = Counter()
    plans = []
    def inspect(db, query, params, kind):
        assert not db.write
        q = shape(query) if isinstance(query, str) else str(type(query))
        tag = kind + ":" + q
        rows[tag] += 1
        if isinstance(query, str) and is_pure_read(query):
            report = original(db, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query,
                              params).fetchone()[0]
            plan = report[0]["Plan"]
            physical[tag] += plan_blocks(plan)
            explained[tag] += 1
            plans.append((tag, plan))
    def execute(db, query, params=None):
        inspect(db, query, params, "execute")
        return original(db, query, params)
    @contextmanager
    def streaming(db, query, params=None):
        inspect(db, query, params, "stream")
        with stream(db, query, params) as result:
            yield result
    with patch.object(Database, "execute", execute), patch.object(Database, "stream", streaming):
        yield rows, physical, explained, plans

def insertion(db, table, row):
    # Table and columns come exclusively from known disposable fixture rows.
    return db.execute("INSERT INTO " + table + "(" + ",".join('"' + k + '"' for k in row)
                      + ") VALUES(" + ",".join("%s" for _ in row) + ")", tuple(row.values()))

def without_id(row):
    return {k:v for k,v in row.items() if k != "id"}

def lane(packet, name):
    return next(x for x in packet["lanes"] if x["id"] == name)

def report_metrics(label, elapsed, captured):
    rows, physical, explained, plans = captured
    ordered = sorted(elapsed)
    detail = []
    for tag, count in rows.most_common():
        detail.append(dict(statement=tag, calls=count, explained=explained[tag],
                           total_buffers=physical[tag]))
    print("TOOL_SCALE " + json.dumps(dict(label=label, samples_ms=elapsed,
        p50_ms=statistics.median(elapsed), p95_nearest_rank_ms=ordered[ceil(.95*len(ordered))-1],
        statements=sum(rows.values()), explained_statements=sum(explained.values()),
        total_buffers=sum(physical.values()), statements_by_shape=detail),
        separators=(",", ":")), flush=True)

class ToolScale(TestCase):
    @classmethod
    def setUpClass(cls):
        require_pin()

    def test_owner_board_relevant_tool_and_archive_scaling(self):
        t = setup_fixture(self, Tasks())
        p = t.p
        self.assertEqual(git("rev-parse", "HEAD"), HEAD)
        with store.database(p.path) as db:
            self.assertEqual(db.execute("SHOW transaction_read_only").fetchone()[0], "on")
            self.assertEqual(db.execute("SHOW server_version_num").fetchone()[0], "190000")
        dan = t.dan.sync()["actor"]
        artifact = echo()
        pending_root = t.key
        t.act(t.dan, "volunteer")
        pending = t.post(t.dan, dict(recipe(pending_root), format="tool", artifact=artifact))
        # Genuine signed publish, independent test and ordered approval.
        released_root = t.post(t.ada, dict(need(), title="Released control"))
        t.key = released_root
        t.act(t.dan, "volunteer")
        released = t.post(t.dan, dict(recipe(released_root), format="tool", artifact=artifact))
        for i, (client, decision, expected) in enumerate((
            (t.cam, "evaluate", "checked"), (t.cam, "approve", "checked"),
            (t.aster, "approve", "active"))):
            page = client.sync()
            args = dict(cases=CASES) if decision == "evaluate" else {}
            receipt = client.review_tool(records(page)[released], grant=page["grant"],
                operation=f"tool-scale-reviewed-{i}", decision=decision,
                reason="Independent fixture examples.", **args)
            self.assertEqual(receipt["state"], expected)
        # Real negative/replacement lineage, never clone an approval or proof.
        negative_root = t.post(t.ada, dict(need(), title="Negative control"))
        t.key = negative_root
        t.act(t.dan, "volunteer")
        old = t.post(t.dan, recipe(negative_root))
        newer = t.post(t.dan, dict(recipe(negative_root), replaces=old))
        t.post(t.bob, evidence(newer, "fail", "Independent synthetic regression"))
        # Archive template: signed ordinary closed root with a volunteer.
        archive_root = t.post(t.ada, dict(need(), title="Closed archive template"))
        t.key = archive_root
        t.act(t.dan, "volunteer")
        t.ada.close(archive_root, grant=t.ada.sync()["grant"], operation="tool-scale-close-template")
        t.key = pending_root
        now = p.now
        start = now // store.DAY * store.DAY
        day = dict(day_start=start, day_end=start + store.DAY)

        def read(source):
            with store.database(p.path) as db:
                self.assertFalse(db.write)
                return source(db)

        def board(db, **options):
            return org_team_board.read(db, now, **day, **options)

        # First validate the original signed pending/active review state and
        # that the private pending draft does not count as a delivered task.
        with store.database(p.path) as db:
            scope = org_peer_access.Scope(db, now, "owner", owner=True, read_only=True)
            exact = org_peers.Board(scope, opportunities=[pending_root, released_root, negative_root],
                                    task_order=True)
            self.assertEqual(exact.records[pending]["state"], "pending")
            self.assertIn(pending, exact._drafts)
            self.assertEqual(exact.records[released]["state"], "active")
            self.assertTrue(exact.records[newer]["contested"])
            self.assertEqual(exact.records[old]["state"], "superseded")
        with p.db() as db:
            def row(table, key):
                return dict(db.execute("SELECT * FROM " + table + " WHERE id=%s", (key,)).fetchone())
            root = row("org_peer_entries", pending_root)
            output = row("org_peer_entries", pending)
            route = dict(db.execute("SELECT * FROM org_tool_reviews WHERE kind='peer' AND tool=%s",
                                    (str(pending),)).fetchone())
            artifact_row = dict(db.execute("SELECT * FROM org_peer_artifacts WHERE entry=%s",
                                           (pending,)).fetchone())
            volunteer = dict(db.execute("SELECT * FROM org_peer_task_events WHERE target=%s AND step='volunteer'",
                                        (pending_root,)).fetchone())
            archived = row("org_peer_entries", archive_root)
            archived_volunteer = dict(db.execute("SELECT * FROM org_peer_task_events WHERE target=%s AND step='volunteer'",
                                                 (archive_root,)).fetchone())
            self.assertEqual((root["state"], output["state"], archived["state"]), ("open","pending","closed"))
            self.assertEqual(route["digest"], digest(json.loads(output["details"])))
            self.assertEqual((volunteer["output"], volunteer["submission"]), (0,0))
            self.assertEqual((archived_volunteer["output"], archived_volunteer["submission"]), (0,0))

        root_ids = [pending_root]
        initial = read(board)
        self.assertEqual(lane(initial, "ready")["count"], 1)
        self.assertEqual(lane(initial, "review")["count"], 1)
        self.assertEqual(lane(initial, "attention")["count"], 1)
        self.assertEqual(lane(initial, "done")["count"], 0)

        def clone_pending(count):
            with p.db() as db:
                base, = db.execute("SELECT max(id) FROM org_peer_entries").fetchone()
                for i in range(count):
                    key = base + 2*i + 1
                    name = f"Scale pending task {key}"
                    details = dict(json.loads(root["details"]), title=name)
                    insertion(db, "org_peer_entries", dict(root, id=key, details=encode(details),
                                                           title_key=title_key(name)))
                    # Output details stay exact (artifact digest, contract, version);
                    # review route is independently remapped to its new immutable ID.
                    insertion(db, "org_peer_entries", dict(output, id=key+1, target=key))
                    insertion(db, "org_tool_reviews", dict(route, tool=str(key+1)))
                    insertion(db, "org_peer_artifacts", dict(artifact_row, entry=key+1))
                    insertion(db, "org_peer_task_events", dict(without_id(volunteer), target=key, through=key))
                    root_ids.append(key)
                advance_fixture_identity(db,"org_peer_entries")
                db.execute("ANALYZE org_peer_entries,org_peer_artifacts,org_tool_reviews,org_peer_task_events")
            # At least one newly cloned branch must pass the real Board route
            # validation rather than merely being held/hidden draft metadata.
            with store.database(p.path) as db:
                scope = org_peer_access.Scope(db, now, "owner", owner=True, read_only=True)
                key = root_ids[-1]
                exact = org_peers.Board(scope, opportunities=[key], task_order=True)
                self.assertEqual(exact.records[key+1]["state"], "pending")
                self.assertIn(key+1, exact._drafts)
                self.assertIsNotNone(exact.records[key+1].get("review"))
                card = org_worklog.View(db, now, "owner").card(f"peer:{key}")
                self.assertEqual(card["work_state"], "accepted")

        def clone_archive(count, other_goal=False):
            # Only retained historical data; no forged approved tool receipts.
            with p.db() as db:
                base, = db.execute("SELECT max(id) FROM org_peer_entries").fetchone()
                goal = "e"*64 if other_goal else archived["goal"]
                if other_goal:
                    self.assertNotEqual(goal, root["goal"])
                old_at = start - 2*store.DAY
                for i in range(count):
                    key = base+i+1
                    name = f"Archive {key}"
                    details = dict(json.loads(archived["details"]), title=name)
                    insertion(db, "org_peer_entries", dict(archived, id=key, goal=goal,
                        created=old_at, changed=old_at, details=encode(details), title_key=title_key(name)))
                    insertion(db, "org_peer_task_events", dict(without_id(archived_volunteer),
                        target=key, through=key, at=old_at))
                advance_fixture_identity(db,"org_peer_entries")
                db.execute("ANALYZE org_peer_entries,org_peer_task_events")

        def expected_order():
            # Each cloned root has exactly the original creation and volunteer
            # timestamp. Team orders identical timestamps by full string key.
            return sorted((f"peer:{k}" for k in root_ids), reverse=True)

        def check_pages(packet):
            keys = expected_order()
            page = lane(packet, "ready")
            self.assertEqual(page["count"], len(keys))
            self.assertEqual([x["key"] for x in page["items"]], keys[:3])
            self.assertTrue(all(x["state"] == "accepted" for x in page["items"]))
            self.assertEqual(lane(packet,"review")["count"],1)
            self.assertEqual(lane(packet,"attention")["count"],1)
            self.assertEqual(lane(packet,"review")["items"][0]["key"],f"peer:{released_root}")
            self.assertEqual(lane(packet,"attention")["items"][0]["key"],f"peer:{negative_root}")
            self.assertEqual(lane(packet,"done")["count"],0)
            if page["before"]:
                next_page = read(lambda db:board(db, lane="ready", before=page["before"]))
                group = lane(next_page,"ready")
                self.assertEqual((group["count"],group["offset"]),(len(keys),3))
                self.assertEqual([x["key"] for x in group["items"]],keys[3:15])
                # Check all API-returned continuations on small workloads;
                # avoid 84 repeated full reads solely for 1000-key paging.
                if len(keys) <= 100:
                    seen = keys[:3]
                    while True:
                        seen.extend(x["key"] for x in group["items"])
                        if not group["before"]:
                            break
                        later = read(lambda db:board(db, lane="ready", before=group["before"]))
                        group = lane(later,"ready")
                    self.assertEqual(seen, keys)
                else:
                    # Deterministic tail cursor uses the exact production
                    # epoch/day/key format and tests the final boundary.
                    with store.database(p.path) as db:
                        scope = org_peer_access.Scope(db,now,"owner",owner=True,read_only=True)
                        at = page["items"][0]["updated"]
                        cursor = org_team_board._Page("ready",[start,start+store.DAY,scope.goal,scope.epoch]).cursor(at,keys[-13])
                    tail = lane(read(lambda db:board(db,lane="ready",before=cursor)),"ready")
                    self.assertEqual(tail["offset"],len(keys)-12)
                    self.assertEqual([x["key"] for x in tail["items"]],keys[-12:])
                    self.assertFalse(tail["before"])
            return page["before"]

        def profile(label, source):
            expected = read(source)
            elapsed = []
            for i in range(RUNS):
                begin = perf_counter()
                actual = read(source)
                elapsed.append(round((perf_counter()-begin)*1000,3))
                self.assertEqual(actual,expected)
            with observed() as capture:
                actual = read(source)
            self.assertEqual(actual,expected)
            report_metrics(label,elapsed,capture)
            return expected

        def sample(label):
            # No provider/model/wasm calls while reading.
            with patch.object(agent_wasm,"run",side_effect=AssertionError("A read must not execute a tool")):
                first = profile(label+"-board",board)
                cursor = check_pages(first)
                if cursor:
                    profile(label+"-continuation",lambda db:board(db,lane="ready",before=cursor))
                headlines = profile(label+"-headlines",lambda db:org_worklog.headlines(db,now))
                roster = cloud_view.snapshot(p.service.swarm,now,owner=True)
                public = cloud_view.snapshot(p.service.swarm,now,owner=False)
                self.assertTrue(all("assignment" not in m for m in public["members"]))
                member = next(m for m in roster["members"] if m["id"] == dan)
                self.assertEqual(member["assignment"],headlines[dan])
                assignment = member["assignment"]
                card = read(lambda db:org_worklog.View(db,now,"owner").card(assignment["key"]))
                self.assertTrue(assignment["active"])
                self.assertEqual(card["work_state"], assignment["work_state"])
                return first, headlines

        for target in (10,100,1000):
            clone_pending(target-len(root_ids))
            stable = sample(f"pending-{target}")
        # Same goal, old closed roots are unrelated to the current lanes but
        # may still matter to headline fallback. Track actual growth separately.
        clone_archive(12000)
        self.assertEqual(sample("pending-1000-same-goal-archived-12000"), stable)
        clone_archive(12000,other_goal=True)
        self.assertEqual(sample("pending-1000-other-goal-archived-12000"), stable)
        # Indexless parity only, not a production deployment recommendation.
        with p.db() as db:
            db.execute("DROP INDEX org_peer_references")
        with store.database(p.path) as db:
            self.assertFalse(index_exists(db,"org_peer_references"))
        self.assertEqual(read(board),stable[0])
        self.assertEqual(read(lambda db:org_worklog.headlines(db,now)),stable[1])
        self.assertEqual(set(git("diff","--name-only").splitlines()),({"studio/org_peers.py","studio/org_peer_methods.py","studio/org_tool_review.py","studio/pg_org.py","studio/pg_workspace.py"} if os.environ["EXPECTED_CACHE"]=="1" else set()))

if __name__ == "__main__":
    main(verbosity=2)
