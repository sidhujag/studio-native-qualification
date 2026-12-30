from tests import test_agent_resource_turn as native
from studio import agent_messages, agent_observation_turn as attention, agent_models, agent_recall
from studio.agent import Agent
from unittest import TestSuite,TextTestRunner
import json,os
from tests import test_agent_operator_accounts as fixture
from studio import agent_inference,agent_model_pool,client_provider
from unittest.mock import patch
from tests import provider_fixtures as http
real_model=agent_models.complete
class Signed(native.Resources):
    def probe(self,learning,step,when):
        self.assertEqual(self.h.sweep(),"idle")
        if learning!="unset": self.f.agent.memory(enabled=learning=="on")
        self.enterContext(patch.dict(os.environ,dict(zip(fixture.NAMES,fixture.KEYS)),AGENT_MODEL_POOLS=fixture.config(accounts=fixture.NAMES)))
        with self.f.agent.store(write=True) as db:
            agent_inference.revoke(db,self.f.agent.actor,"llama:personal")
            agent_inference.grant(db,self.f.agent.actor,route=fixture.MODEL,key_env=agent_model_pool.reference(fixture.fixture.LABEL),private=True,input_rate=2,output_rate=4,efforts=["low"],calls=40,budget_micros=1000000)
        self.f.agent.prefer(fixture.MODEL)
        msg=self.ask("How much capacity is still available?")
        self.intermediate_text="MAGNOLIA-21997: I picked a measurement."
        self.selector="CYPRESS-16912: I will inspect the calibration list."
        attempts=[];gone=[];sent=[];history=[];wakes=[]
        self.model.side_effect=real_model
        self.enterContext(patch.object(agent_models,"HTTPConnection",side_effect=AssertionError("offline")))
        client=self.enterContext(patch.object(client_provider,"HTTPSConnection")).return_value
        refused=[]
        self.enterContext(patch.object(agent_models,"HTTPSConnection",side_effect=AssertionError("offline")))
        def on_connect():
            idx=len(sent)+1
            attempts.append(idx)
            if step==idx and when!="ordinary" and when!="refusal" and not gone and (when!="second" or refused):
                x=Agent(self.f.agent.path)
                with x.store() as db:
                    ident=next(i["id"] for i in attention.iter_observations(db,x,["studio_chat"]) if i["source_id"]==msg)
                x.consume_observations([ident],retain=False)
                gone.append(x.open_observations([ident]))
        client.connect.side_effect=on_connect
        def response():
            data=json.loads(client.request.call_args.kwargs["body"])
            prompt=data["input"]
            prior=['CYPRESS' in prompt,'MAGNOLIA' in prompt]
            idx=len(sent)+1
            if gone:history.append(prior)
            if idx==step and when in ("first","second","refusal") and not refused:
                refused.append(idx)
                return http.reply(fixture.BUSY,503)
            sent.append(idx)
            if idx==1:
                text=self.selector
                call=("list_resources",{})
            elif idx==2:
                method=next(r for r in json.loads(prompt)["resources"] if r["method"]=="capacity")
                text=self.intermediate_text
                call=("use_resource",dict(choice=method["key"],purpose="Coordinate the release.",arguments_json="{}"))
            else:
                text=self.result
                call=None
            doc=http.response(usage=dict(input_tokens=60,output_tokens=35,cost_micros=7))
            doc["output"][-1]["content"][0]["text"]=text
            if call:
                name,args=call
                doc["output"].append(dict(type="function_call",name=name,call_id="n1",arguments=json.dumps(args),status="completed"))
            return http.reply(doc)
        client.getresponse.side_effect=response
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
        print("OBSERVED",when,learning,step,json.dumps(dict(attempts=attempts,sent=sent,revealed=history,receipts=receipts,wakes=wakes,jobs=jobs,host=launch,answers=self.answers())),flush=True)
        if when not in ("ordinary","refusal"):self.assertEqual(gone,[dict(items=[])])
        self.assertFalse(any(any(pair) for pair in history))
        self.assertEqual(sent,[1,2,3])
        self.assertEqual(client.request.call_count,3+len(refused))
        self.assertEqual((jobs,launch),(1,1))
        self.assertEqual(self.answers(),[self.result])
        self.assertEqual(sum(r[1] for r in receipts),180);self.assertEqual(sum(r[2] for r in receipts),105)
        self.assertEqual(sum(r[3] for r in receipts),21)
suite=TestSuite()
for mode in ["on"]:
    for step in [2,3]:
        for when in ["ordinary","refusal","direct","first","second"]:
            name="check_"+mode+"_"+str(step)+"_"+when
            setattr(Signed,name,lambda self,m=mode,s=step,w=when:self.probe(m,s,w))
            suite.addTest(Signed(name))
raise SystemExit(not TextTestRunner(verbosity=2).run(suite).wasSuccessful())

