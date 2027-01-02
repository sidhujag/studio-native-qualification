"""Exercise ordered DM pagination with both ordinary and relay events."""
from history_compare import PostgresReplayScope,seed,hist,TextTestRunner
def check(case):
 f=case.fixture()
 f.dm("My original question?")
 f.client.acknowledge_events(f.client.events()["cursor"])
 with f.team.db() as db:
  seed(db,f,50,f.member)
  ids=[row[0] for row in db.execute("SELECT event_id FROM org_chat_log WHERE thread=%s ORDER BY event_id DESC",("dm:"+f.member,))]
  assert len(ids)>=50
  hidden=set()
  for group in ([],ids[:5]+ids[7::4],ids):
   for ident in group:
    if ident in hidden:continue
    db.execute("""INSERT INTO org_portable_relay(operation,event,sender,recipient,source,target,kind,parent,checksum,received)
          VALUES(%s,%s,'owner',%s,'a','b','note','','placeholder',%s)""",("relay-test-"+str(ident),ident,f.member,f.team.now))
    hidden.add(ident)
   for refresh in (False,True):
    if refresh:db.execute("ANALYZE org_chat_log,org_events,org_portable_relay")
    before=None
    got=[]
    pages=0
    while True:
     page=hist.page(db,f.team.now,f.member,"",limit=10,**({"before":before} if before else {}))
     got.extend(item["id"] for item in page["items"])
     pages+=1
     if not page.get("before"):break
     before=page["before"]
     assert pages<10
    expected=[item for item in ids if item not in hidden]
    print(dict(relays=len(hidden),visible=len(got),pages=pages,refresh=refresh),flush=True)
    case.assertEqual(got,expected)
if __name__=="__main__":
 name="test_quiet_replay_and_dense_own_history_use_scoped_indexes"
 case=PostgresReplayScope(name)
 setattr(case,name,lambda:check(case))
 raise SystemExit(not TextTestRunner(verbosity=1).run(case).wasSuccessful())
