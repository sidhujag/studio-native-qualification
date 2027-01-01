"""Matched read-only owner Board work: actual authorized handoffs, same complete page and SQL plans."""
import importlib.util
import json
import os
from statistics import median
from time import perf_counter
from unittest import TestCase
from unittest.mock import patch

from scripts import bench_team_board as bench
from studio import org_store, org_team_board, org_peers, org_peer_tasks, org_peer_access
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import plan_blocks

spec=importlib.util.spec_from_file_location("studio._prior_team_board",os.path.join(os.environ["CI_WORK"],"old-team-board.py"))
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def complete(db,day,reader,**page):
    return reader(db,day+bench.DAY//2,day_start=day,day_end=day+bench.DAY,**page)


def full(board,roots):
    return board.scope.db.execute("""SELECT *, NULL AS workers FROM org_peer_task_events
        WHERE target=ANY(%s::bigint[]) ORDER BY id""",(roots,))


def measured(db,day,reader,**page):
    original=db.execute
    plans=[]
    def capture(query,params=None):
        rows=original(query,params)
        if isinstance(query,str) and "org_peer_task_events" in query and query.lstrip().startswith(("SELECT","WITH seats AS")):
            # Both exact product query forms here are pure authorized SELECTs.
            report=original("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+query,params).fetchone()[0][0]
            plan=report["Plan"]
            plans.append(dict(rows=rows.rowcount,actual=plan["Actual Rows"],blocks=plan_blocks(plan),
                              execution_ms=report["Execution Time"],temp=plan.get("Temp Written Blocks",0)))
        return rows
    with patch.object(db,"execute",capture):
        result=complete(db,day,reader,**page)
    return result,plans


class DenseBoardPressure(TestCase):
    def pressure(self,n):
        team=setup_fixture(self,bench.Placement())
        day=(team.now//bench.DAY+2)*bench.DAY
        members=bench.roster(team,n,departments=True)
        tasks=bench.dense_tasks(team,members[:-3],day)
        keys=[int(ref.split(":")[1]) for ref in tasks["attention"]]
        sender,recipient,successor,final=members[1],members[-3],members[-2],members[-1]

        def act(targets,actor,step,member=""):
            with team.db() as db:
                board=org_peers.Board(org_peer_access.Scope(db,day+5,actor),opportunities=targets)
                for key in targets:
                    task=org_peer_tasks.summary(board,key)
                    org_peer_tasks.apply(board,dict(target=key,step=step,member=member,
                        body="Check the remaining package.",stamp=task["stamp"]))

        def compare(state, *, measure=True):
            with org_store.database(team.path) as db:
                revision=team.path.revision()
                current=complete(db,day,org_team_board.read)
                cursor=next(row["before"] for row in current["lanes"] if row["id"]=="attention")
                for page in ({},dict(lane="attention",before=cursor)):
                    label="continuation" if page else "overview"
                    with patch.object(org_team_board,"_card_events",full):
                        expected=complete(db,day,org_team_board.read,**page)
                    readers={"old":prior.read,"new":org_team_board.read}
                    for reader in readers.values():
                        self.assertEqual(complete(db,day,reader,**page),expected)
                    if measure:
                        timings={k:[] for k in readers}
                        for order in (("old","new"),("new","old"),("old","new")):
                            for k in order:
                                start=perf_counter()
                                output=complete(db,day,readers[k],**page)
                                timings[k].append((perf_counter()-start)*1000)
                                self.assertEqual(output,expected)
                        result={}
                        for k,reader in readers.items():
                            output,plans=measured(db,day,reader,**page)
                            self.assertEqual(output,expected)
                            self.assertEqual(len(plans),2,(k,state,label,plans))
                            result[k]=dict(ms=median(timings[k]),samples=timings[k],
                                rows=sum(x["rows"] for x in plans),
                                blocks=sum(x["blocks"] for x in plans),plans=plans)
                        print("BOARD_PHYSICAL",json.dumps(dict(members=n,workers=n-3,state=state,page=label,**result)),flush=True)
                        if state=="declined" and n>=100:
                            self.assertLess(result["new"]["rows"],result["old"]["rows"])
                self.assertEqual(team.path.revision(),revision)

        compare("independent")
        act(keys,sender,"transfer",recipient)
        for _ in range(3):
            act(keys[:2],sender,"update")
        act(keys,recipient,"decline")
        compare("declined")
        act(keys[:1],sender,"transfer",successor)
        act(keys[:1],successor,"accept")
        act(keys[:1],successor,"transfer",final)
        act(keys[:1],final,"accept")
        act(keys[:1],final,"submit")
        act(keys[:1],members[0],"approve",final)
        compare("accepted")
        # A changed current seat has to fall back to the original complete scoped replay.
        with team.db() as db:
            db.execute("UPDATE org_members SET role='Release reviewer' WHERE id=%s",(members[2],))
        compare("changed_seat",measure=False)

    def test_ten(self): self.pressure(10)
    def test_hundred(self): self.pressure(100)
    def test_thousand(self): self.pressure(1000)
