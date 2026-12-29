"""Synthetic signed manager CPU report plan parity; no product source edits."""
import argparse, json, os, pathlib, subprocess, sys
from psycopg.conninfo import conninfo_to_dict
parser=argparse.ArgumentParser()
parser.add_argument("--partition",required=True)
parser.add_argument("--expected",required=True)
a,_=parser.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="b482d59704cc0cf276379cc832e11e6dc6c304f9"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="9f56889a699ccc4dbd9d8f947d88d28f513f55b1"
assert not git("status","--porcelain")
params=conninfo_to_dict(os.environ["STUDIO_TEST_PG_URL"])
assert params["host"]=="127.0.0.1" and params["dbname"]=="studio_fixture" and params["user"]=="studio_app"
assert sys.version_info[:3]==(3,14,11)
sys.path.insert(0,os.getcwd())
import psycopg
with psycopg.connect(os.environ["STUDIO_TEST_PG_URL"]) as db:
    assert db.info.hostaddr=="127.0.0.1" and db.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]==190000
print("DIAGNOSTIC_EXACT",a.partition,expected["head"],expected["tree"],flush=True)

from contextlib import contextmanager
from unittest import TestSuite, TextTestRunner
from unittest.mock import patch
from uuid import uuid4
from studio import organization, org_store as store
from studio.pg_org import Database
from tests.native_pg_metrics import plan_blocks
from tests.test_arrival_exact_inbox import ExactInbox

OLD = "e.id NOT IN (SELECT event_id FROM org_delivery)"
NEW = "NOT EXISTS (SELECT 1 FROM org_delivery d WHERE d.event_id=e.id)"

def relation_nodes(plan):
    nodes=[]
    if plan.get("Relation Name") == "org_delivery":
        nodes.append(dict(node=plan["Node Type"],index=plan.get("Index Name"),
                          loops=plan.get("Actual Loops",0),rows=plan.get("Actual Rows",0),
                          rejected=plan.get("Rows Removed by Filter",0),blocks=plan_blocks(plan)))
    for child in plan.get("Plans",()):
        nodes.extend(relation_nodes(child))
    return nodes

@contextmanager
def diagnose(label):
    original=Database.execute
    observed=[]
    def compare(db, query, params=None):
        if isinstance(query,str) and OLD in query and "FROM org_events e JOIN org_chat_log l" in query:
            assert query.count(OLD)==1
            alternative=query.replace(OLD,NEW)
            plans=[]
            for sql in (query,alternative):
                plan=original(db,"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+sql,params).fetchone()[0][0]["Plan"]
                plans.append(dict(blocks=plan_blocks(plan),delivery=relation_nodes(plan)))
            a=original(db,query,params).fetchall()
            b=original(db,alternative,params).fetchall()
            assert list(map(dict,a))==list(map(dict,b))
            print("INBOX_DELIVERY_DIAGNOSTIC",label,"rows",len(a),"current",plans[0],
                  "correlated",plans[1],flush=True)
            observed.append(plans)
        return original(db,query,params)
    with patch.object(Database,"execute",compare):
        yield
    assert observed, "Actual signed inbox must execute the target query"

class DeliveryExclusion(ExactInbox):
    def test_diagnostic(self):
        selected=self.owner("Which shared resources are available to you?")
        later=self.owner("An independent current request.")
        def inbox(label):
            with diagnose(label):
                return self.target.inbox()["result"]["messages"]
        before=inbox("small-inbox")
        self.assertEqual([m["id"] for m in before],[selected,later])
        request=dict(event=selected,source=before[0]["source"],lookup=dict(action="resources"))
        def exact(label):
            with diagnose(label):
                return self.target.exchange("poll",request)
        page=exact("small-exact")
        with self.team.db() as db:
            version=store.settings(db)["version"]
        unrelated=organization.act(self.team.service.swarm,dict(action="message",version=version,
            request_id=uuid4().hex,member_id=self.fixture.ids["Dan"],body="Historical unrelated reply"),
            now=self.team.now)["event_id"]
        start=self.retained(unrelated,0)
        with self.team.db() as db:
            db.executemany("INSERT INTO org_delivery VALUES(%s,%s,%s)",
                           ((key,1,"Historical acknowledged source") for key in range(start,start+12000)))
            db.execute("ANALYZE org_delivery,org_events,org_chat_log")
        self.assertEqual(inbox("grown-inbox"),before)
        self.assertEqual(exact("grown-exact"),page)
        with self.team.db() as db:
            db.execute("INSERT INTO org_delivery VALUES(%s,%s,%s)",(selected,1,"Historical acknowledged source"))
        self.assertEqual([m["id"] for m in inbox("acknowledged-control")],[later])

result=TextTestRunner(verbosity=2).run(TestSuite([DeliveryExclusion("test_diagnostic")]))
assert not git("status","--porcelain")
raise SystemExit(not result.wasSuccessful())
