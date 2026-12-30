from tests import test_agent_resource_turn as native
from studio import agent_messages, agent_observation_turn as attention, agent_models, agent_recall
from studio.agent import Agent
from unittest import TestSuite,TextTestRunner
import json
class Signed(native.Resources):
    def probe(self,learning,step):
        self.assertEqual(self.h.sweep(),"idle")
        if learning!="unset": self.f.agent.memory(enabled=learning=="on")
        msg=self.ask("How much capacity is still available?")
        self.intermediate_text="MAGNOLIA-21997: I picked a measurement."
        self.selector="CYPRESS-16912: I will inspect the calibration list."
        attempts=[];gone=[];sent=[];history=[];wakes=[]
        def model(route,prompt,*args,**kw):
            idx=len(sent)+1
            prior=['CYPRESS' in prompt,'MAGNOLIA' in prompt]
            attempts.append((idx,*prior))
            if step==idx and not gone:
                x=Agent(self.f.agent.path)
                with x.store() as db:
                    ident=next(i["id"] for i in attention.iter_observations(db,x,["studio_chat"]) if i["source_id"]==msg)
                x.consume_observations([ident],retain=False)
                gone.append(x.open_observations([ident]))
            kw["before_post"]()
            if gone:history.append(prior)
            sent.append(idx)
            if idx==1:
                return agent_models.NativeTurn(self.selector,dict(id="resource-list",name="list_resources",arguments={})),(60,35)
            return self.model_answer(route,prompt,*args,**kw)
        self.model.side_effect=model
        job=False
        for _ in range(6):
            wake=self.wake();wakes.append(wake)
            if wake=="waiting" and not job:
                with self.f.db() as db:job=bool(db.execute('SELECT count(*) FROM org_peer_host_jobs').fetchone()[0])
                if job:self.assertEqual(self.h.sweep(),"completed")
            if self.answers():break
        with self.f.agent.store() as db:
            receipts=[tuple(r) for r in db.execute("SELECT state,inputs,outputs,cost,reason FROM agent_model_runs ORDER BY rowid")]
        with self.f.db() as db:jobs=db.execute('SELECT count(*) FROM org_peer_host_jobs').fetchone()[0]
        launch=sum(p["data"].get("action")=="host_request" for p in self.f.sent)
        print("OBSERVED",learning,step,json.dumps(dict(attempts=attempts,sent=sent,revealed=history,receipts=receipts,wakes=wakes,jobs=jobs,host=launch,answers=self.answers())),flush=True)
        if step:self.assertEqual(gone,[dict(items=[])])
        self.assertFalse(any(any(pair) for pair in history))
        self.assertEqual(sent,[1,2,3])
        self.assertEqual((jobs,launch),(1,1))
        self.assertEqual(self.answers(),[self.result])
        self.assertEqual(sum(r[1] for r in receipts),180);self.assertEqual(sum(r[2] for r in receipts),105)
suite=TestSuite()
for mode in ["on","off","unset"]:
    for step in [0,1,2,3]:
        name="check_"+mode+"_"+str(step)
        setattr(Signed,name,lambda self,m=mode,s=step:self.probe(m,s))
        suite.addTest(Signed(name))
raise SystemExit(not TextTestRunner(verbosity=2).run(suite).wasSuccessful())
