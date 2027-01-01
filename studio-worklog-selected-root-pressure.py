"""Qualification-only paired current Worklog candidate; native PostgreSQL."""
import inspect
import sys
import unittest
from contextlib import nullcontext
from statistics import median
from time import perf_counter
from unittest.mock import patch
from studio import org_worklog as log, org_peer_access
from tests.test_worklog import Worklog, need, recipe, measure_reads, advance_fixture_identity

SOURCE=inspect.getsource(log._candidates)
start=SOURCE.index("        rows = scope.db.execute(f\"\"\"WITH roots AS MATERIALIZED")
stop=SOURCE.index("\n    else:",start)
SELECTED='''        outputs = """coalesce((SELECT max(greatest(r.created,r.changed))
            FROM org_peer_entries r
            WHERE r.goal=%(goal)s AND r.kind='contribution' AND r.target=e.id),0)"""
        rows = scope.db.execute(f"""WITH roots AS MATERIALIZED (
            SELECT e.id,e.actor,e.seat,e.state,e.created,e.changed,{key} AS sort_key
            FROM org_peer_entries e WHERE e.goal=%(goal)s AND e.kind='opportunity'
            {states} {audience} {cursor}
        ), involved AS (
            SELECT id FROM roots WHERE actor=ANY(%(authors)s::text[])
            UNION
            SELECT r.id FROM roots r JOIN org_peer_claims c ON c.entry=r.id
                WHERE c.actor=%(member)s
            UNION
            SELECT r.id FROM roots r JOIN org_peer_task_events t ON t.target=r.id
                WHERE t.actor=%(member)s OR t.member=%(member)s
            UNION
            SELECT r.id FROM roots r JOIN org_peer_entries c ON c.target=r.id
                WHERE c.goal=%(goal)s AND c.kind='contribution' AND c.actor=%(member)s
        ) SELECT e.id,e.actor,e.seat,e.state,greatest(e.created,e.changed,{history},{outputs}) AS updated,e.sort_key
        FROM roots e JOIN involved i ON i.id=e.id
        ORDER BY updated DESC,sort_key DESC""", params)'''
CANDIDATE=SOURCE[:start]+SELECTED+SOURCE[stop:]
ns={}
exec(compile(CANDIDATE,"<selected-root Worklog candidate>","exec"),vars(log),ns)

def candidate():
    return patch.object(log,"_candidates",ns["_candidates"])


class Pressure(Worklog):
    def seed_archive(self, archive, contribution, receipt, count):
        if not count:
            return
        with self.p.db() as db:
            base=db.execute("SELECT max(id) FROM org_peer_entries").fetchone()[0]
            eventbase=db.execute("SELECT max(id) FROM org_peer_task_events").fetchone()[0]
            fields="goal,actor,seat,name,created,kind,target,audience,circle,details,state,reason,changed,title_key"
            db.execute(f"""INSERT INTO org_peer_entries(id,{fields})
                SELECT %s::bigint+2*i-1,{fields}
                FROM org_peer_entries CROSS JOIN generate_series(1,%s::integer) g(i) WHERE id=%s""",
                (base,count,archive))
            outputs=fields.replace("kind,target,", "kind,%s::bigint+2*i-1,")
            db.execute(f"""INSERT INTO org_peer_entries(id,{fields})
                SELECT %s::bigint+2*i,{outputs}
                FROM org_peer_entries CROSS JOIN generate_series(1,%s::integer) g(i) WHERE id=%s""",
                (base,base,count,contribution))
            events="actor,seat,name,at,step,member,recipient,body,through,output,submission,reservation,progress"
            db.execute(f"""INSERT INTO org_peer_task_events(id,target,{events})
                SELECT %s::bigint+i,%s::bigint+2*i-1,{events}
                FROM org_peer_task_events CROSS JOIN generate_series(1,%s::integer) g(i) WHERE id=%s""",
                (eventbase,base,count,receipt))
            advance_fixture_identity(db,"org_peer_entries")
            advance_fixture_identity(db,"org_peer_task_events")
            db.execute("ANALYZE org_peer_entries, org_peer_task_events, org_peer_claims")

    def test_pressure(self):
        t=self.t
        original=t.key
        archive=t.post(t.ada,dict(need(),title="Closed archive work"))
        t.key=archive
        t.act(t.dan,"volunteer")
        update=t.act(t.dan,"update",body="Retained scale history.")["id"]
        output=t.post(t.dan,recipe(archive))
        t.ada.close(archive,grant=t.ada.sync()["grant"],operation="pressure-archive")
        t.key=original
        manager=self.ada.sync()["actor"]
        # Actual exclusive claim in a neighboring branch; owner and signed
        # participant paths still decide current authority after candidates.
        claim=t.post(t.ada,dict(need(exclusive=True),title="Live claim"))
        t.dan.claim(claim,grant=t.dan.sync()["grant"],operation="pressure-claim")
        # Actual history recipient (manager's offer), not just receipt author.
        offer=t.post(t.cam,dict(need(),title="Current offered work"))
        t.key=offer
        t.act(t.cam,"offer",t.dan)
        t.act(t.dan,"accept")
        t.key=original
        seeded=0
        for n in (10,100,1000,10000):
            self.seed_archive(archive,output,update,n-seeded)
            seeded=n
            for label,member in (("sparse",self.person),("dense-author",manager),("dense-worker",self.other)):
                def metadata():
                    with self.p.db() as db:
                        scope=org_peer_access.Scope(db,self.p.now,"owner",owner=True,read_only=True)
                        return list(log._candidates(scope,None,public=False,historical=True,member=member))
                def signed():
                    return self.bob.worklog(member=member)
                def owner():
                    return self.owner(member)
                def sample(read):
                    expected=read()
                    with measure_reads() as work:
                        actual=read()
                    self.assertEqual(actual,expected)
                    times=[]
                    for _ in range(3):
                        start=perf_counter(); again=read(); times.append((perf_counter()-start)*1000)
                        self.assertEqual(again,expected)
                    def nodes(plan):
                        if plan.get("Subplan Name")=="CTE roots" or plan.get("Node Type") in ("Aggregate","Group","Unique"):
                            yield (plan.get("Subplan Name") or plan["Node Type"],plan["Actual Rows"]*plan["Actual Loops"])
                        for child in plan.get("Plans",()):
                            yield from nodes(child)
                    return actual,work.blocks,len(work.statements),round(median(times),3),[x for p in work.plans for x in nodes(p)]
                for surface,read in (("metadata",metadata),("signed",signed),("owner",owner)):
                    old=sample(read)
                    with candidate():
                        new=sample(read)
                    self.assertEqual(new[0],old[0])
                    if surface=="metadata":
                        self.assertEqual(len(old[0]),len({r[0] for r in old[0]}))
                        if label=="sparse":
                            self.assertEqual([r[0] for r in old[0]],[original])
                        else:
                            self.assertGreaterEqual(len(old[0]),n+1)
                    print("WORKLOG_SELECTED_ROOT_PRESSURE",n,label,surface,
                        dict(old_blocks=old[1],new_blocks=new[1],old_statements=old[2],new_statements=new[2],
                             old_ms=old[3],new_ms=new[3],old_groups=old[4],new_groups=new[4]),flush=True)


CONTROLS=(
    "test_signed_member_page_does_not_project_unrelated_retained_tasks",
    "test_signed_candidate_pages_match_full_board_across_audiences_and_ties",
    "test_title_search_pages_before_limit",
    "test_historical_member_title_search_matches_existing_list",
    "test_cross_team_work_does_not_move_a_member_or_open_their_dms",
    "test_output_and_status_stay_current_after_withdrawal",
    "test_same_second_cursors_include_every_task_once",
    "test_invalid_filters_and_shutdown",
)
if __name__=="__main__":
    lane=sys.argv[1]
    if lane=="pressure":
        suite=unittest.TestSuite([Pressure("test_pressure")])
        context=nullcontext()
        count=1
    else:
        assert lane in ("baseline-controls","candidate-controls")
        suite=unittest.TestSuite(Worklog(name) for name in CONTROLS)
        context=candidate() if lane=="candidate-controls" else nullcontext()
        count=len(CONTROLS)
    assert suite.countTestCases()==count
    with context:
        result=unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful() and result.testsRun==count and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
    print("QUAL_WORKLOG_SELECTED_ROOT",lane,count,flush=True)
