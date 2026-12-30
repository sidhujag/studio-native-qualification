from tests import test_agent_resource_turn as native
from studio import agent_messages, agent_observation_turn as attention, agent_models, agent_recall
from studio.agent import Agent
from unittest import TestSuite,TextTestRunner
import json
from unittest.mock import patch
from tests import provider_fixtures as http
real_model=agent_models.complete
class Signed(native.Resources):
    def probe(self,learning,step):
        self.assertEqual(self.h.sweep(),"idle")
        self.f.agent.memory(enabled=True)
        from studio import agent_memory as m,agent_local
        with self.f.agent.store(write=True) as db:
            for key,topic,parents in [('elm77','Orchard',[]),('fern77','Available capacity',['elm77'])]:
                self.assertTrue(m._remember(db,key,'personal',dict(topic=topic,insight=key+' '+topic,importance=2,summary='',parents=parents,origins={}),agent_local.now()))
        msg=self.ask("How much capacity is still available?")
        self.intermediate_text="MAGNOLIA-21997: I picked a measurement."
        self.selector="CYPRESS-16912: I will inspect the calibration list."
        attempts=[];gone=[];sent=[];history=[];wakes=[]
        self.model.side_effect=real_model
        client=self.enterContext(patch.object(agent_models,"HTTPConnection")).return_value
        self.enterContext(patch.object(agent_models,"HTTPSConnection",side_effect=AssertionError("offline")))
        saw=[];retry=[];offered=[];learned=[];wire=[]
        def on_connect():
            idx=len(sent)+1
            attempts.append(idx)
            if step==idx and gone and len(retry)==0:
                x=Agent(self.f.agent.path)
                if learning=="grant":
                    from studio import agent_inference
                    with x.store(write=True) as db:agent_inference.revoke(db,x.actor,"llama:personal")
                elif learning=="parent": self.assertEqual(x.forget_reflection("elm77"),2)
                retry.append(learning)
            if step==idx and not gone:
                x=Agent(self.f.agent.path)
                with x.store() as db:
                    ident=next(i["id"] for i in attention.iter_observations(db,x,["studio_chat"]) if i["source_id"]==msg)
                learned.append(any("ACORN" in str(k) for k in x.reflections("Available capacity")))
                x.consume_observations([ident],retain=False)
                gone.append(x.open_observations([ident]))
        client.connect.side_effect=on_connect
        def response():
            data=json.loads(client.request.call_args.kwargs["body"])
            prompt=next(m["content"] for m in data["messages"] if m["role"]=="user")
            tools={t["function"]["name"]:t["function"] for t in data.get("tools",[])}
            props=tools.get("remember_reflection",{}).get("parameters",{}).get("properties",{})
            cards=json.loads(prompt).get("your_memory",{}).get("reminders",[])
            numbers=[r["number"] for r in cards]
            used=props.get("used",{}).get("items",{}).get("enum",[])
            replacing=props.get("replaces",{}).get("enum",[])
            wire.append((numbers,used,replacing))
            print("ENUM78",learning,step,len(sent)+1,json.dumps(dict(discarded=bool(gone),numbers=numbers,used=used,replaces=replacing,stale=sorted((set(used)|set(replacing))-set(numbers)-{0}))),flush=True)
            prior=['CYPRESS' in prompt,'MAGNOLIA' in prompt]
            idx=len(sent)+1
            saw.append(['fern77' in prompt,'ACORN' in prompt])
            if gone:history.append(prior+['ACORN' in prompt])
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
            message=dict(role="assistant",content=text)
            if call:
                name,args=call
                message["tool_calls"]=[dict(id="native-call-1",type="function",function=dict(name=name,arguments=json.dumps(args)))]
            if idx==1 or (step and idx==step):
                offer=next(row["function"] for row in data["tools"] if row["function"]["name"]=="remember_reflection")
                fields=dict(topic="Available capacity",insight="ACORN-6312: capacity needs a fresh measurement.",importance="high",summary="",feeling="",performance=None,used=[],replaces=0)
                if idx==step:
                    self.assertTrue(gone)
                    fields.update(used=[1],replaces=1,insight="OAK-5123: retired reference should never change another marker.")
                    print("OFFER78",idx,dict(stale=1 in used and 1 not in numbers))
                filtered={k:fields[k] for k in offer["parameters"]["properties"]}
                offered.append(sorted(filtered))
                message.setdefault("tool_calls",[]).append(dict(id="acorn2",type="function",function=dict(name="remember_reflection",arguments=json.dumps(filtered))))
            return http.reply(dict(model=data["model"],choices=[dict(finish_reason="tool_calls" if message.get("tool_calls") else "stop",message=message)],usage=dict(prompt_tokens=60,completion_tokens=35)))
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
        print("OBSERVED",learning,step,json.dumps(dict(attempts=attempts,sent=sent,revealed=history,receipts=receipts,wakes=wakes,jobs=jobs,host=launch,answers=self.answers())),flush=True)
        print("MEMO",learning,step,dict(offered=offered,saw=saw,retry=retry,learned=learned),flush=True)
        for numbers,used,replacing in wire:
            self.assertEqual(used,numbers)
            self.assertEqual(replacing,[0]+numbers if numbers else [])
        self.assertTrue(offered)
        state=Agent(self.f.agent.path).reflections("Available capacity")
        print("RETAINED78",step,dict(independent="fern77" in str(state),retired="ACORN" in str(state),rewritten="OAK-5123" in str(state)))
        self.assertIn("fern77",str(state))
        if step:
            self.assertNotIn("OAK-5123",str(state))
            self.assertNotIn("ACORN",str(state))
        self.assertTrue(saw[0][0])
        if step:
            self.assertEqual(gone,[dict(items=[])])
            self.assertEqual(learned,[True])
        elif not step:self.assertTrue(saw[1][1])
        if learning in ("grant","parent"):
            self.assertEqual(retry,[learning])
            self.assertEqual(sent,list(range(1,step)))
            self.assertEqual(client.request.call_count,len(sent))
            self.assertEqual((jobs,launch),(int(step==3),int(step==3)))
            self.assertEqual(self.answers(),[])
            return
        self.assertFalse(any(any(pair) for pair in history))
        self.assertEqual(sent,[1,2,3])
        self.assertEqual(client.request.call_count,3)
        self.assertEqual((jobs,launch),(1,1))
        self.assertEqual(self.answers(),[self.result])
        self.assertEqual(sum(r[1] for r in receipts),180);self.assertEqual(sum(r[2] for r in receipts),105)
suite=TestSuite()
for mode in ["direct"]:
    for step in ([0,2,3] if mode=="direct" else [2,3]):
        name="check_"+mode+"_"+str(step)
        setattr(Signed,name,lambda self,m=mode,s=step:self.probe(m,s))
        suite.addTest(Signed(name))
raise SystemExit(not TextTestRunner(verbosity=2).run(suite).wasSuccessful())
