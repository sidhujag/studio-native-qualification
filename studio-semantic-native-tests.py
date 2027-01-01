"""Exact optional semantic file search, with no live provider calls."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from studio import agent_files,agent_inference as ai,agent_models,agent_semantic as semantic,agent_store
from studio.agent import Agent

ROUTE="openai:text-embedding-3-small"
KEY="fixture-embedding-credential-001"


class SemanticFiles(TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(TemporaryDirectory()))
        self.a=Agent.create(self.root/"one","One")
        self.b=Agent.create(self.root/"two","Two")
        self.enterContext(patch.dict(os.environ,{"OPENAI_API_KEY":KEY},clear=False))
        self.posts=[]
        self.on_connect=lambda:None
        self.on_read=lambda:None
        self.bad=""
        self.enterContext(patch.object(semantic,"HTTPSConnection",self.connection))

    def connection(self, host, timeout):
        self.assertEqual((host,timeout),("api.openai.com",90))
        case=self
        class Response:
            status=200
            headers={"Content-Type":"application/json"}
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def getheader(self,key,default=""): return self.headers.get(key,default)
            def read(self,limit):
                case.on_read()
                req=case.posts[-1]
                dim=semantic.ROUTES[ROUTE]
                # A deterministic synthetic embedding: semantic geometry,
                # not lexical overlap. The query has no matching source terms.
                data=[]
                for i,text in enumerate(req["input"]):
                    vector=[1.0,0.0] if i==0 or "ocean vessel" in text else [0.0,1.0]
                    data.append(dict(object="embedding",index=i,embedding=vector+[0.0]*(dim-2)))
                if case.bad=="duplicate":
                    data[-1]["index"]=0
                if case.bad=="wrong-model":
                    req=dict(req,model="different")
                reply=dict(object="list",model=req["model"],data=list(reversed(data)),
                           usage=dict(prompt_tokens=73,total_tokens=73))
                if case.bad=="unknown":
                    reply.pop("usage")
                result=json.dumps(reply,separators=(",",":")).encode()
                case.assertLessEqual(len(result),limit)
                return result
        class Connection:
            def set_debuglevel(self,n): case.assertEqual(n,0)
            def connect(self): case.on_connect()
            def close(self): pass
            def request(self,method,path,*,body,headers):
                case.assertEqual((method,path),("POST","/v1/embeddings"))
                case.assertEqual(headers["Authorization"],"Bearer "+KEY)
                value=json.loads(body)
                case.assertEqual(set(value),{"model","input","encoding_format"})
                case.assertEqual(value["model"],ROUTE.partition(":")[2])
                case.assertNotIn(KEY,body.decode())
                # The existing model reservation has already committed,
                # and network callbacks can acquire the original writer.
                with case.a.store(write=True) as db:
                    selfrow=db.execute("SELECT state FROM agent_model_runs WHERE route=? ORDER BY rowid DESC LIMIT 1",(ROUTE,)).fetchone()
                    case.assertEqual(selfrow["state"],"unknown")
                case.posts.append(value)
            def getresponse(self): return Response()
        return Connection()

    def grant(self,**kw):
        terms=dict(route=ROUTE,key_env="OPENAI_API_KEY",private=True,
                   payer="semantic-payer",calls=4,budget_micros=100000,input_rate=1000,output_rate=0)
        terms.update(kw)
        with self.a.store(write=True) as db:
            return ai.grant(db,self.a.actor,**terms)

    def file(self,text='tree branch '*350+'ocean vessel '*350):
        return self.a.file("create",name="source.txt",text=text)

    def search(self,item,operation="semantic-search",offset=0,query="transportation"):
        return self.a.semantic_files.search(ident=item["id"],sha256=item["sha256"],
            offset=offset,query=query,route=ROUTE,operation=operation,objective="semantic-file")

    def test_paged_utf8_coverage_and_provider_neutral_exact_rank(self):
        body=('forest "🚀"\\\n' * 9000)+'ocean vessel'
        item=self.file(body)
        seen=[]
        offset=0
        with self.a.store() as db:
            while offset<item["bytes"]:
                page=semantic.page(db,self.a.actor,item["id"],item["sha256"],offset,"transportation")
                self.assertGreater(page["next_offset"],offset)
                self.assertLessEqual(len(page["chunks"]),semantic.PAGE_CHUNKS)
                seen.extend(part["text"] for part in page["chunks"])
                vectors=[[1.,0.]]+[[1.,0.] if "ocean vessel" in part["text"] else [0.,1.] for part in page["chunks"]]
                result=semantic.rank(page,vectors)
                self.assertLessEqual(len(agent_store.encode(result).encode()),agent_files.READ_BYTES)
                for match in result["matches"]:
                    self.assertEqual(body.encode()[match["offset"]:match["end_offset"]].decode(),match["text"])
                offset=page["next_offset"]
            self.assertEqual("".join(seen),body)
            self.assertFalse(result["complete"])
            with self.assertRaises(ValueError):
                semantic.rank(page,[[float("nan"),1.]]*len(vectors))
        self.assertEqual(self.posts,[])

    def test_explicit_sdk_grant_actual_http_and_immutable_receipt(self):
        item=self.file()
        self.grant()
        self.assertEqual([r["route"] for r in self.a.semantic_files.discover()],[ROUTE])
        result=self.search(item)
        self.assertEqual(result["state"],"completed",result)
        self.assertEqual(result["tokens"],dict(input_tokens=73,output_tokens=0))
        self.assertEqual(len(self.posts),1)
        self.assertEqual(self.posts[0]["input"][0],"transportation")
        self.assertTrue(result["result"]["complete"])
        first=result["result"]["matches"][0]
        self.assertIn("ocean vessel",first["text"])
        self.assertEqual(self.a.file("read",id=item["id"],sha256=item["sha256"],offset=first["offset"])["text"][:len(first["text"])],first["text"])
        self.assertEqual(self.search(item),result)
        self.assertEqual(len(self.posts),1)
        with self.a.store() as db:
            row=db.execute("SELECT kind,payer,dispatches,inputs,outputs,estimate FROM agent_model_runs WHERE request_id='semantic-search'").fetchone()
            self.assertEqual(tuple(row),("helper","semantic-payer",1,73,0,73))
            self.assertEqual(ai._window(db,"semantic-payer",int(__import__("time").time()))[0],1)
            history=ai.export_state(db,self.a.actor)["agent_model_runs"]
            self.assertEqual(history[0]["text"],"")  # no selected file bytes in portable history
            self.assertEqual(history[0]["inputs"],73)
        archive=self.root/"portable"
        self.a.export(archive)
        self.assertNotIn("ocean vessel",archive.read_text())

    def test_unconfigured_denied_budget_and_not_a_conversation_route(self):
        item=self.file()
        self.assertEqual(self.search(item)["state"],"held")
        self.assertEqual(self.posts,[])
        self.grant(budget_micros=1)
        self.assertEqual(self.search(item)["state"],"held")
        self.assertEqual(self.posts,[])
        with self.a.store(write=True) as db:
            with self.assertRaises(ValueError):
                ai.prefer(db,self.a.actor,route=ROUTE,now=1)
        self.assertEqual(agent_models.capabilities(ROUTE)["modalities"],["embedding"])
        with agent_store.database(self.a.path,detached=True) as db:
            with self.assertRaises(ValueError):
                ai.infer(db,self.a.actor,"Not embedding.",objective="ordinary",request_id="ordinary",
                         now=1,route=ROUTE)
        self.assertEqual(self.posts,[])

    def test_grant_or_exact_file_changes_before_post_send_nothing(self):
        self.grant()
        item=self.file()
        def changed():
            self.a.file("append",id=item["id"],sha256=item["sha256"],offset=item["bytes"],text="Changed.")
        self.on_connect=changed
        result=self.search(item)
        self.assertEqual(result["state"],"failed",result)
        self.assertEqual(self.posts,[])
        current=self.a.file("list")["files"][0]
        def revoked():
            with self.a.store(write=True) as db:
                ai.revoke(db,self.a.actor,ROUTE)
        self.on_connect=revoked
        result=self.search(current,operation="revoked")
        self.assertEqual(result["state"],"failed",result)
        self.assertEqual(self.posts,[])

    def test_stale_file_after_paid_response_preserves_charge_without_snippets(self):
        self.grant()
        item=self.file()
        self.on_read=lambda:self.a.file("append",id=item["id"],sha256=item["sha256"],offset=item["bytes"],text="Changed.")
        result=self.search(item)
        self.assertEqual(result["state"],"held",result)
        self.assertEqual(result["text"],"")
        self.assertNotIn("result",result)
        self.assertEqual(result["tokens"]["input_tokens"],73)
        self.assertEqual(len(self.posts),1)
        with self.a.store() as db:
            receipt=ai.receipt(db,self.a.actor,"semantic-search")
            self.assertEqual(receipt["state"],"completed")
            self.assertEqual(receipt["tokens"]["input_tokens"],73)

    def test_invalid_vectors_known_usage_and_unknown_receipt_not_retried(self):
        self.grant()
        item=self.file()
        self.bad="duplicate"
        failed=self.search(item)
        self.assertEqual(failed["state"],"failed",failed)
        self.assertEqual(failed["tokens"],dict(input_tokens=73,output_tokens=0))
        self.assertEqual(self.search(item),failed)
        self.bad="unknown"
        unknown=self.search(item,operation="unknown-search")
        self.assertEqual(unknown["state"],"unknown",unknown)
        self.assertEqual(self.search(item,operation="unknown-search"),unknown)
        self.assertEqual(len(self.posts),2)

    def test_other_actor_empty_and_wrong_digest_never_dispatch(self):
        item=self.file()
        self.grant()
        with self.assertRaises(ValueError):
            self.b.semantic_files.search(ident=item["id"],sha256=item["sha256"],offset=0,
                query="transportation",route=ROUTE,operation="other",objective="semantic-file")
        self.assertEqual(self.search(item,offset=item["bytes"])["state"],"empty")
        with self.assertRaises(ValueError):
            self.search(dict(item,sha256="0"*64))
        self.assertEqual(self.posts,[])


    def model_grant(self,route="llama:semantic-native",payer="semantic-payer"):
        with self.a.store(write=True) as db:
            ai.grant(db,self.a.actor,route=route,payer=payer,private=True,calls=12)

    def call(self,item,ident="semantic-native"):
        return dict(id=ident,name=agent_files.NAME,arguments=dict(action="semantic",id=item["id"],
            name=ROUTE,sha256=item["sha256"],offset=0,text="transportation"))

    def test_native_work_actual_helper_budget_and_cold_checkpoint(self):
        from studio import agent_iterative
        from tests.test_agent_iterative import native_reply
        route="llama:semantic-native"
        self.model_grant(route)
        self.grant()
        item=self.file()
        complete=agent_models.complete
        turns=[]
        def model(selected,prompt,**kw):
            if selected==ROUTE:
                return complete(selected,prompt,**kw)
            body=json.loads(prompt)
            turns.append(body)
            tool=next(f for f in kw["functions"] if f["name"]==agent_files.NAME)
            if len(turns)==1:
                self.assertIn("semantic",tool["parameters"]["properties"]["action"]["enum"])
                self.assertNotIn("ocean vessel",prompt)
                return agent_models.native_turn("",self.call(item),kw["functions"]),(30,8)
            result=body["previous_local_results"][agent_files.NAME]["result"]
            self.assertEqual(result["state"],"completed")
            self.assertIn("ocean vessel",result["matches"][0]["text"])
            self.assertEqual(result["sha256"],item["sha256"])
            return native_reply("answer","Reviewed the relevant span.")
        goal=self.a.goal("Find the relevant span.",text="Review own file.",
            loop=dict(route=route,effort="low",steps=4,budget_micros=100000))
        with patch.object(agent_models,"complete",side_effect=model),patch.object(agent_iterative.Iterative,"_commit",side_effect=RuntimeError("lost checkpoint")):
            with self.assertRaisesRegex(RuntimeError,"lost checkpoint"):
                self.a.run(goal=goal,steps=1)
        self.assertEqual(len(self.posts),1)
        self.assertEqual(len(turns),1)
        with self.a.store() as db:
            rows=db.execute("""SELECT r.route,s.task FROM agent_model_steps s JOIN agent_model_runs r USING(actor,usage_ref)
                WHERE s.goal=? ORDER BY r.rowid""",(goal,)).fetchall()
            self.assertEqual([tuple(row) for row in rows],[(route,"iteration"),(ROUTE,"tool")])
            self.assertGreater(agent_iterative._spent(db,self.a.actor,goal),0)
        with patch.object(agent_models,"complete",side_effect=model):
            self.assertEqual(Agent(self.a.path).run(goal=goal,steps=1)["state"],"ready")
            self.assertEqual(len(turns),1)
            result=Agent(self.a.path).run(goal=goal,steps=3)
        self.assertEqual(result["state"],"completed",result)
        self.assertEqual(len(turns),2)
        self.assertEqual(len(self.posts),1)

    def test_native_work_insufficient_total_budget_never_dispatches_helper(self):
        from tests.test_agent_iterative import native_reply
        route="llama:semantic-native"
        self.model_grant(route)
        self.grant()
        item=self.file()
        count=[]
        def model(selected,prompt,**kw):
            self.assertEqual(selected,route)
            count.append(prompt)
            if len(count)==1:
                return agent_models.native_turn("",self.call(item),kw["functions"]),(30,8)
            result=json.loads(prompt)["previous_local_results"][agent_files.NAME]["result"]
            self.assertEqual(result["state"],"held")
            self.assertNotIn("matches",result)
            return native_reply("answer","No semantic allowance.")
        goal=self.a.goal("Find the relevant span.",text="Review own file.",
            loop=dict(route=route,effort="low",steps=4,budget_micros=10))
        with patch.object(agent_models,"complete",side_effect=model):
            result=self.a.run(goal=goal,steps=4)
        self.assertEqual(result["state"],"completed",result)
        self.assertEqual(len(count),2)
        self.assertEqual(self.posts,[])
        with self.a.store() as db:
            self.assertFalse(db.execute("SELECT 1 FROM agent_model_runs WHERE route=?",(ROUTE,)).fetchone())

    def test_native_live_and_meet_actual_embedding_once(self):
        from studio import agent_live
        from types import SimpleNamespace
        for context in ("private","meet"):
            with self.subTest(context=context):
                self.a=Agent.create(self.root/context,context)
                live_route="openai:gpt-realtime"
                with self.a.store(write=True) as db:
                    ai.grant(db,self.a.actor,route=live_route,payer="semantic-payer",private=True,
                             calls=8,key_env="OPENAI_API_KEY",provider_managed=True,input_rate=1000,output_rate=1000)
                    db.execute("""INSERT INTO agent_model_runs(actor,request_id,kind,scope,started,state,route,payer,
                        objective,reserve,tools,delegate) VALUES(?,?, 'live','private',?,'unknown',?,?, 'voice',0,'[]',0)""",
                        (self.a.actor,"call-"+context,int(__import__("time").time()),live_route,"semantic-payer"))
                self.grant(calls=2)
                item=self.file()
                request="call-"+context
                grant=agent_live.Grant("","","",context,"ticket",self.a,self.a,SimpleNamespace(live_route=live_route),{})
                with patch.object(agent_live.Grant,"current",return_value=True),patch.object(agent_live.Grant,"observer_current",return_value=True),patch.object(agent_live,"_row",return_value=dict(request=request,state="open",session="open")),patch.object(agent_live,"_private_keys",return_value=()):
                    tool=grant.file_tools()[0]
                    self.assertIn("semantic",tool["parameters"]["properties"]["action"]["enum"])
                    value=json.dumps(self.call(item)["arguments"])
                    result=grant.live_tool(agent_files.NAME,"one",value)["result"]
                    self.assertEqual(result["state"],"completed",result)
                    self.assertIn("ocean vessel",result["matches"][0]["text"])
                    self.assertEqual(grant.live_tool(agent_files.NAME,"one",value)["result"],result)
                    self.assertIn("error",grant.live_tool(agent_files.NAME,"one",json.dumps(dict(self.call(item)["arguments"],text="Other")))["result"])
                with self.a.store() as db:
                    local=ai.receipt(db,self.a.actor,request)["local_results"][agent_files.NAME]["result"]
                    self.assertEqual(local,result)
        self.assertEqual(len(self.posts),2)

    def test_native_actual_serialized_openai_tool_schema(self):
        from studio import client_provider
        self.grant()
        self.model_grant()
        item=self.file()
        with self.a.store() as db:
            functions=agent_files.contract(db,self.a.actor,semantic_routes=semantic.routes(db,self.a.actor,"llama:semantic-native"))
        called=[]
        class Wire:
            def set_debuglevel(self,n): pass
            def connect(self): pass
            def close(self): pass
            def request(self,method,path,*,body,headers):
                called.append(json.loads(body))
                self.path=path
            def getresponse(self):
                from tests.provider_fixtures import reply
                from contextlib import closing
                call=dict(type="function_call",name=agent_files.NAME,call_id="actual-wire",status="completed",
                          arguments=json.dumps(dict(action="semantic",id=item["id"],name=ROUTE,sha256=item["sha256"],offset=0,text="transportation")))
                return closing(reply(dict(status="completed",usage=dict(input_tokens=30,output_tokens=8),output=[call])))
        with patch.object(client_provider,"HTTPSConnection",lambda *a,**kw:Wire()):
            result,counts=agent_models.complete("openai:gpt-5.4-mini","Select a search.",effort="low",
                key=KEY,functions=functions,before_post=lambda:None)
        self.assertEqual(counts,(30,8))
        tool,=called[0]["tools"]
        self.assertTrue(tool["strict"])
        self.assertIn("semantic",tool["parameters"]["properties"]["action"]["enum"])
        call=result.call if isinstance(result.call,dict) else result.call[0]
        self.assertEqual(call["arguments"]["name"],ROUTE)
        self.assertEqual(self.posts,[])


    def test_signed_direct_and_group_native_semantic_continuation(self):
        from functools import partial
        from studio import agent_arrival as wire,agent_arrival_mail as mail,agent_messages
        route="llama:semantic-native"
        complete=agent_models.complete
        for kind in ("message","group"):
            with self.subTest(kind=kind):
                self.a=Agent.create(self.root/("signed-"+kind),"Reader")
                self.model_grant(route)
                self.grant(calls=12,peer_calls=6,peer_budget_micros=50000)
                self.a.prefer(route,effort="low")
                self.a.memory(enabled=True)
                self.a.continuation(dict(route=route,effort="low",steps=4,budget_micros=100000))
                item=self.file()
                signer=wire.Ed25519PrivateKey.generate()
                workspace,ref,member,origin=wire._public(signer),"c"*32,"reader","https://studio.invalid:443"
                with self.a.store(write=True) as db:
                    device=wire.seed(db)
                    db.execute("""UPDATE arrival_link SET workspace=?,reference=?,origin=?,serial=1,id=1,
                        state='placed',member=?""",(workspace,ref,origin,member))
                message=dict(id=10,kind=kind,sender="peer-alex-id",subject="Build check",body="Find the context.",
                             can_reply=True,reply_to=None,recipient_rank="staff")
                if kind=="group":
                    message.update(group_id=5,revision=1,as_member=dict(name="Reader",role="Tester"),subject="Group #5")
                message["source"]=agent_store.digest([ref,member,1,message])
                pending=[message]
                delivered=[]
                requests=[]
                def transport(packet):
                    proof=wire._verify(device,b"request",packet)
                    self.assertEqual((proof["workspace"],proof["reference"]),(workspace,ref))
                    action,data=proof["action"],proof["data"]
                    requests.append((action,data))
                    if action=="poll" and set(data)<={"media_previews"}:
                        result=dict(enabled=True,messages=list(pending),contacts=[dict(id="peer-alex-id",name="Alex Lane",role="Build reviewer")])
                    elif action=="poll" and set(data)=={"delivered","checksum"}:
                        result={}
                    elif action=="poll" and set(data)=={"event","source"}:
                        result=dict(enabled=True,messages=[m for m in pending if m["id"]==data["event"] and m["source"]==data["source"]],contacts=[])
                    elif action=="events":
                        after=data["after"]
                        result=dict(events=[],more=False,cursor=agent_messages.issue_event_cursor(signer,ref,member,after,after,[]))
                    elif action=="deliver":
                        self.assertEqual((data["event"],data["source"]),(message["id"],message["source"]))
                        delivered.append(data)
                        pending.clear()
                        result=dict(state="delivered",event=110)
                    else:
                        raise AssertionError((action,data))
                    return wire._signed(signer,b"reply",dict(request=agent_store.digest(packet),id=1,state="placed",member=member,result=result))
                send=partial(transport)
                send.studio_origin=origin
                turns=[]
                def choose(selected,prompt,**kw):
                    if selected==ROUTE:
                        return complete(selected,prompt,**kw)
                    turns.append(json.loads(prompt))
                    if len(turns)==1:
                        tool=next(f for f in kw["functions"] if f["name"]==agent_files.NAME)
                        self.assertIn("semantic",tool["parameters"]["properties"]["action"]["enum"])
                        return agent_models.native_turn("",self.call(item),kw["functions"]),(30,8)
                    result=turns[-1]["previous_local_results"][agent_files.NAME]["result"]
                    self.assertEqual(result["state"],"completed",result)
                    self.assertIn("ocean vessel",result["matches"][0]["text"])
                    return agent_models.NativeTurn("Reviewed the relevant local span."),(30,8)
                before=len(self.posts)
                with patch.object(agent_models,"complete",side_effect=choose):
                    first=mail.run_one(Agent(self.a.path),send,automatic=True,mail_tools=True,decide=True)
                    self.assertEqual(first["state"],"ready",first)
                    self.assertFalse(delivered)
                    second=mail.run_one(Agent(self.a.path),send,automatic=True,mail_tools=True,decide=True)
                    self.assertEqual(second["state"],"delivered",second)
                self.assertEqual(len(self.posts),before+1)
                self.assertEqual(len(turns),2)
                self.assertEqual(delivered[0]["body"],"Reviewed the relevant local span.")
                self.assertNotIn("ocean vessel",str(requests))
                with self.a.store() as db:
                    helper=db.execute("SELECT kind,peer_reply FROM agent_model_runs WHERE route=?",(ROUTE,)).fetchone()
                    self.assertEqual(tuple(helper),("helper",1))


class SemanticAssigned(TestCase):
    connection=SemanticFiles.connection
    call=SemanticFiles.call
    grant=SemanticFiles.grant
    file=SemanticFiles.file

    def check(self,calls,expect):
        from tests import test_agent_assignment as assigned
        from tests.borrowed_fixture import setup_fixture
        from studio import agent_assignment
        case=setup_fixture(self,assigned.Assigned())
        case.prepare(calls=calls,model_calls=12)
        self.a=case.agent
        self.posts=[]
        self.on_connect=lambda:None
        self.on_read=lambda:None
        self.bad=""
        self.enterContext(patch.dict(os.environ,{"OPENAI_API_KEY":KEY},clear=False))
        self.enterContext(patch.object(semantic,"HTTPSConnection",self.connection))
        self.grant(payer="self",calls=12)
        case.agent.continuation(dict(route=assigned.base.LOCAL,effort="low",steps=5,budget_micros=100000))
        item=self.file()
        goal=case.start()
        turns=[]
        def choose(route,prompt,**kw):
            if route==ROUTE:
                return assigned._native_complete(route,prompt,**kw)
            turns.append(prompt)
            tool=next(f for f in kw["functions"] if f["name"]==agent_files.NAME)
            if len(turns)==1:
                self.assertEqual("semantic" in tool["parameters"]["properties"]["action"]["enum"],expect)
                if not expect:
                    return agent_models.NativeTurn("No remaining paid retrieval allowance."),(30,8)
                return agent_models.native_turn("",self.call(item),kw["functions"]),(30,8)
            result=json.loads(prompt)["previous_local_results"][agent_files.NAME]["result"]
            self.assertEqual(result["state"],"completed")
            self.assertIn("ocean vessel",result["matches"][0]["text"])
            return assigned.task_update("Checked the relevant exact file span."),(30,8)
        case.model.side_effect=choose
        for _ in range(5):
            state=case.wake()
            if state in ("waiting","completed","held","unknown","failed"):
                break
        with self.a.store() as db:
            used,unknown=agent_assignment._counts(db,self.a.actor,goal)
            self.assertFalse(unknown)
            self.assertEqual(used,3 if expect else 1)
        self.assertEqual(len(self.posts),1 if expect else 0)
        self.assertEqual(case.model.call_count,5 if expect else 3)
        self.assertEqual(case.history()["task"]["state"],"submitted" if expect else "working")
        self.assertNotIn("ocean vessel",str(case.history()["events"]))

    def test_exact_assignment_model_call_allowance(self): self.check(5,True)
    def test_last_assignment_decision_does_not_offer_paid_helper(self): self.check(3,False)
