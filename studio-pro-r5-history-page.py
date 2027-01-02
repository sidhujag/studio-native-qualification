"""Measure two successive pages on the exact installed code."""
from history_compare import PostgresReplayScope,seed,hist,TextTestRunner,measured
import json
def check(case):
 f=case.fixture()
 f.dm("My original question?")
 f.client.acknowledge_events(f.client.events()["cursor"])
 with f.team.db() as db:
  seed(db,f,50000,'coordinator')
  for stage in ('1k','11k','message_stats','related_stats'):
   if stage=='1k':seed(db,f,1000,f.member)
   if stage=='11k':seed(db,f,10000,f.member)
   if stage=='message_stats':db.execute("ANALYZE org_chat_log,org_events")
   if stage=='related_stats':db.execute("ANALYZE org_private_exchanges,org_simulated_events,org_chat_answers,org_chat_groups,org_portable_relay")
   last=db.execute("SELECT max(id) FROM org_events").fetchone()[0]
   before=None
   for n in range(2):
    work=[]
    with measured(db,work=work):
     page=hist.page(db,f.team.now,f.member,"",limit=10,**({"before":before} if before else {}))
    ids=[x["id"] for x in page["items"]]
    case.assertEqual(ids,list(range(last-10*n,last-10*n-10,-1)))
    before=page["before"]
    print(json.dumps(dict(stage=stage,page=n+1,work=sum(work),ids=ids,cursor=before)),flush=True)
if __name__=="__main__":
 name="test_quiet_replay_and_dense_own_history_use_scoped_indexes"
 case=PostgresReplayScope(name)
 setattr(case,name,lambda:check(case))
 raise SystemExit(not TextTestRunner(verbosity=1).run(case).wasSuccessful())
