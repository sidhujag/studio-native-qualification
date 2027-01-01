"""Single valid operation, with either memory setting. The next request must distinguish two distinct outcomes."""
import json,shutil,unittest
import round_memory as r

class OneTimer(unittest.TestCase):
    setUp=r.ReminderFollowup.setUp
    run_batch=r.ReminderFollowup.run_batch
    def check(self, memory, cancel):
        if memory: self.base.memory(enabled=True)
        goal=self.base.goal("Cancel the next check and tell me its exact name." if cancel else
                            "Choose a time between five and ten minutes from now, set a release reminder and give me the exact time.")
        if not cancel:
            with self.base.store(write=True) as db:
                generation,_=r.agent_reminders.approval(db,self.base.actor)
                for n in range(12):
                    self.assertTrue(r.agent_reminders.schedule(db,self.base.actor,generation,f"seed-{n}",dict(at=r.NOW+30+n,reason=f"Earlier {n}"),now=r.NOW))
        first=[]; then=[]
        for topic,at in [("Redwood",r.NOW+332),("Bluebell",r.NOW+541)]:
            worker=r.Agent(shutil.copy(self.base.path,self.root/topic))
            if cancel:
                with worker.store(write=True) as db:
                    generation,_=r.agent_reminders.approval(db,worker.actor)
                    timer=r.agent_reminders.schedule(db,worker.actor,generation,"seed",dict(at=r.NOW+30,reason=topic),now=r.NOW)
                initial,follow=self.run_batch(worker,goal,[],[timer])
                self.assertIn(topic.encode(),initial)
                with worker.store() as db: self.assertEqual(r.agent_reminders.pending(db),[])
            else:
                initial,follow=self.run_batch(worker,goal,[r.operation("schedule_reminder","r1",at=at,reason="Release")],[])
                with worker.store() as db:
                    self.assertEqual(db.execute("SELECT deadline FROM goals WHERE objective='Release'").fetchone()[0],at)
            first.append(initial); then.append(follow)
        if not cancel: self.assertEqual(first[0],first[1])
        receipt=json.loads(json.loads(then[0])["input"])["previous_local_results"]
        result=receipt["cancel_reminder" if cancel else "schedule_reminder"]
        self.assertTrue(result["ok"])
        metadata=result["result"]
        if cancel:
            self.assertTrue(metadata["canceled"])
            self.assertEqual(metadata["reason"],"Redwood")
        else:
            self.assertTrue(metadata["id"])
            self.assertEqual((metadata["at"],metadata["reason"]),(r.NOW+332,"Release"))
        print("memory",memory,"cancel" if cancel else "schedule","identical follow-up",then[0]==then[1],"receipt",receipt,flush=True)
        self.assertTrue(then[0]!=then[1],"Next request cannot distinguish the two successful results.")
        for body,value in zip(then,["Redwood","Bluebell"] if cancel else [r.NOW+332,r.NOW+541]):
            self.assertIn(str(value).encode(),body)
    def test_cancel_off(self): self.check(False,True)
    def test_cancel_on(self): self.check(True,True)
    def test_schedule_off(self): self.check(False,False)
    def test_schedule_on(self): self.check(True,False)
if __name__=="__main__":unittest.main(verbosity=2)
