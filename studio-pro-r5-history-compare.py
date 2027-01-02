"""Compare visible history pages under several PostgreSQL query plans."""
from tests.test_event_replay_scale import PostgresReplayScope
from tests.native_signed_checks import measured,advance_identity
from studio import org_agent_history as hist
from unittest.mock import patch
from unittest import TextTestRunner
import json
old_filter=hist.source_filter
def variant(db,version):
 s=old_filter(db)
 if version in ("relay","both"):
    s=s.replace("NOT EXISTS (SELECT 1 FROM org_portable_relay rly WHERE rly.event=e.id)","(SELECT 1 FROM org_portable_relay rly WHERE rly.event=e.id) IS NULL")
 if version in ("reports","both"):
    s=s.replace("NOT EXISTS (SELECT 1 FROM org_chat_answers a WHERE a.message=e.id","(SELECT 1 FROM org_chat_answers a WHERE a.message=e.id").replace("('personal_account','private_note'))","('personal_account','private_note') LIMIT 1) IS NULL")
 return s
def seed(db,f,n,peer):
 first=db.execute("SELECT max(id) FROM org_events").fetchone()[0]
 db.execute("""INSERT INTO org_events(id,member_id,peer_id,kind,title,body,created_at)
 SELECT %s::bigint+i,'owner',%s,'message','Update','Synthetic conversation.',%s
 FROM generate_series(1,%s::integer) i""",(first,peer,f.team.now,n))
 db.execute("INSERT INTO org_chat_log(event_id,thread) SELECT %s::bigint+i,%s FROM generate_series(1,%s::integer) i",(first,'dm:'+peer,n))
 advance_identity(db,"org_events")
def plan_summary(p):
 return [(p["Node Type"],p.get("Relation Name",""),p["Actual Rows"])]+[s for c in p.get("Plans",()) for s in plan_summary(c)]
def measure(db,f,stage):
 expected={}
 for version in ('original','relay','reports','both'):
  with patch.object(hist,"source_filter",side_effect=lambda db:variant(db,version)):
   before=None
   for index in range(2):
    plans=[];work=[];by={}
    with measured(db,work=work,plans=plans,relation_work=by):
     page=hist.page(db,f.team.now,f.member,"",limit=10,**({"before":before} if before else {}))
    assert page==expected.setdefault(index,page) and len(page["items"])==10
    before=page["before"]
    details=plan_summary(plans[work.index(max(work))])
    print(json.dumps(dict(stage=stage,variant=version,page=index+1,first=page["items"][0]["id"],work=sum(work),scans=by.get("org_chat_log"),plan=details)),flush=True)
def check(case):
 f=case.fixture()
 f.dm("My original question?")
 f.client.acknowledge_events(f.client.events()["cursor"])
 with f.team.db() as db:
  seed(db,f,50000,"coordinator")
  seed(db,f,1000,f.member)
  measure(db,f,"1k")
  seed(db,f,10000,f.member)
  measure(db,f,"11k")
  db.execute("ANALYZE org_chat_log,org_events")
  measure(db,f,"11k message stats")
  db.execute("ANALYZE org_private_exchanges,org_simulated_events,org_portable_relay,org_chat_answers,org_chat_groups")
  measure(db,f,"11k all stats")
if __name__=="__main__":
 name="test_quiet_replay_and_dense_own_history_use_scoped_indexes"
 case=PostgresReplayScope(name)
 setattr(case,name,lambda:check(case))
 raise SystemExit(not TextTestRunner(verbosity=1).run(case).wasSuccessful())
