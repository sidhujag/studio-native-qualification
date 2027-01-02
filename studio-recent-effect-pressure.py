"""Read-only recall pressure after synthetic, exact local-effect settlement."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json,time,statistics

from studio import agent_inference,agent_local_effects,agent_recall,agent_store
from studio.agent import Agent

class RecentEffectPressure(TestCase):
    def test_current_effect_tail_cost_and_late_settlement_order(self):
        for method in ("socket.socket.connect","socket.getaddrinfo"):
            self.enterContext(patch(method,side_effect=AssertionError("Offline only.")))
        for count in (10,100,1000,10000):
            with self.subTest(count=count),TemporaryDirectory() as tmp:
                actor=Agent.create(Path(tmp)/"worker","Synthetic local reader")
                actor.memory(enabled=True)
                with actor.store(write=True) as db:
                    agent_inference.install(db)
                    expected=[]
                    def one(request,when,started,kind):
                        call="call-"+request
                        db.execute("""INSERT INTO agent_model_runs(actor,request_id,kind,scope,started,state,proposed)
                            VALUES(?,?,?,'private',?,'completed',?)""",(actor.actor,request,kind,started,
                                agent_store.encode(dict(own_requests=[dict(key=agent_store.digest(call),
                                  name="schedule_reminder",at=when,position=0)])) if kind=="ordinary" else "{}"))
                        self.assertTrue(agent_local_effects.record(db,actor.actor,request,call,"schedule_reminder",
                            dict(at=when+120,reason="Synthetic local result "+request),at=when,
                            source="direct" if kind=="ordinary" else "private_call",origins={},deferred=True))
                        expected.append("effect:"+request+":0")
                    for i in range(count):
                        one(f"record-{i}",1000+i,1000+i,"ordinary" if i%2==0 else "live")
                    one("late-live",1000+count,1,"live")
                    raw=db.execute("SELECT proposed FROM agent_model_runs WHERE request_id='late-live'").fetchone()[0]
                    self.assertEqual(json.loads(raw)["own_effects"][0]["at"],1000+count)
                cold=Agent(actor.path)
                with cold.store() as db:
                    before=db.total_changes
                    def measure(fn):
                        ticks=[]; timings=[]; values=None
                        for trial in range(3):
                            counter=[0]
                            db.set_progress_handler(lambda:counter.__setitem__(0,counter[0]+1) or 0,100)
                            start=time.perf_counter()
                            try:
                                got=fn()
                            finally:
                                elapsed=time.perf_counter()-start
                                db.set_progress_handler(None,0)
                            ticks.append(counter[0]);timings.append(elapsed*1000)
                            if values is None:values=got
                            else:self.assertEqual(values,got)
                        return values,statistics.median(ticks),statistics.median(timings)
                    recent,ticks,wall=measure(lambda:list(agent_recall._local_effect_observations(db,cold,recent=24)))
                    self.assertEqual([r[0] for r in recent],expected[-24:][::-1])
                    self.assertEqual(recent[0][0],"effect:late-live:0")
                    self.assertTrue(all(r[5]["ok"] for r in recent))
                    exact,eticks,ewall=measure(lambda:list(agent_recall._local_effect_observations(db,cold,only=["effect:late-live:0"])))
                    self.assertEqual(exact,[recent[0]])
                    work,wticks,wwall=measure(lambda:agent_recall.recent_work(db,cold,limit=4,authored=True))
                    self.assertEqual([r["id"] for r,_ in work],expected[-4:][::-1])
                    self.assertEqual(before,db.total_changes)
                    self.assertFalse(db.execute("SELECT 1 FROM sqlite_master WHERE name='agent_model_effect_cache'").fetchone())
                    print("RECENT_EFFECT_PRESSURE",json.dumps(dict(rows=count+1,recent=len(recent),
                        recent_vm100=ticks,recent_ms=round(wall,3),exact_vm100=eticks,exact_ms=round(ewall,3),
                        automatic_vm100=wticks,automatic_ms=round(wwall,3),newest=recent[0][0],
                        automatic_count=len(work))),flush=True)
