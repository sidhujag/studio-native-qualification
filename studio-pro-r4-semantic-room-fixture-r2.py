"""R4 payer-wide continuation room; native signed fixtures, all providers synthetic."""
import json, os
from unittest import TestCase
from unittest.mock import patch
from studio import agent_files,agent_inference as ai,agent_models,agent_semantic as semantic,agent_store,agent_local
from studio.agent import Agent
from tests.test_agent_semantic import SemanticFiles, ROUTE, KEY
from tests.test_agent_iterative import native_reply
from tests.borrowed_fixture import setup_fixture
from tests.native_work_fixture import actual_functions

class SharedCallRoom(TestCase):
    setUp=SemanticFiles.setUp
    connection=SemanticFiles.connection
    grant=SemanticFiles.grant
    file=SemanticFiles.file
    call=SemanticFiles.call
    @property
    def corrected(self):
        return os.environ.get("R4_VARIANT","candidate")=="candidate"

    def configure(self,route,cap,payer="semantic-payer"):
        with self.a.store(write=True) as db:
            ai.grant(db,self.a.actor,route=route,payer=payer,private=True,calls=cap)
        self.grant(payer=payer,calls=12,peer_calls=8,peer_budget_micros=50000)

    def choose_file(self,item,functions,expected):
        tool=next(f for f in functions if f["name"]==agent_files.NAME)
        choices=tool["parameters"]["properties"]["action"]["enum"]
        self.assertIn("search",choices)
        self.assertEqual("semantic" in choices,expected)
        action=self.call(item)
        if not expected:
            action["arguments"].update(action="search",name="",text="ocean vessel")
        return agent_models.native_turn("",action,functions),(30,8)

    def work(self,cap,*,race=""):
        route,other="llama:semantic-native","llama:semantic-other"
        self.configure(route,cap)
        with self.a.store(write=True) as db:
            ai.grant(db,self.a.actor,route=other,payer="semantic-payer",private=True,calls=12)
        item=self.file()
        real=agent_models.complete
        expected=cap>=3 or not self.corrected
        turns=[]
        def spend():
            with agent_store.database(self.a.path,detached=True) as db:
                result=ai.infer(db,self.a.actor,"Another independently approved task.",objective="other",
                    request_id="other-payer-job",now=agent_local.now(),route=other,context="private")
            self.assertEqual(result["state"],"completed",result)
        def model(selected,prompt,**kw):
            if selected==ROUTE:return real(selected,prompt,**kw)
            if selected==other:return "Independent local answer.",(8,4)
            self.assertEqual(selected,route)
            body=json.loads(prompt);turns.append(body)
            if len(turns)==1:
                return self.choose_file(item,kw["functions"],expected)
            result=body["previous_local_results"][agent_files.NAME]["result"]
            self.assertIn("ocean vessel",result["matches"][0]["text"])
            return native_reply("answer","Reviewed the relevant span.")
        goal=self.a.goal("Find the relevant span.",text="Review own file.",loop=dict(route=route,effort="low",steps=4,budget_micros=100000))
        if race=="before":self.on_connect=spend
        if race=="after":self.on_read=spend
        with patch.object(agent_models,"complete",side_effect=model):
            result=self.a.run(goal=goal,steps=4)
            if race=="before":
                # A new actual same-payer operation consumed the future call
                # after reservation but before HTTP request bytes.
                self.assertEqual(len(self.posts),0 if self.corrected else 1)
                with self.a.store() as db:
                    helper=db.execute("SELECT state,inputs,outputs FROM agent_model_runs WHERE route=?",(ROUTE,)).fetchone()
                    self.assertEqual(tuple(helper),("failed",0,0) if self.corrected else ("completed",73,0))
                return
            if race=="after" or cap==2 and not self.corrected:
                self.assertEqual(len(self.posts),1)
                self.assertEqual(len(turns),1)
                self.assertEqual(result["state"],"ready",result)
                self.assertIn("rolling call or spend allowance",result["reason"])
                self.assertGreater(result["retry_at"],agent_local.now())
                for _ in range(2):
                    parked=Agent(self.a.path).run(goal=goal,steps=4)
                    self.assertNotEqual(parked["state"],"completed",parked)
                    self.assertEqual(len(turns),1)
                    self.assertEqual(len(self.posts),1)
                with self.a.store() as db:
                    proposal=json.loads(db.execute("SELECT proposed FROM agent_model_runs WHERE route=? ORDER BY rowid LIMIT 1",(route,)).fetchone()[0])
                    effect,=proposal["own_effects"]
                    self.assertEqual(effect["result"]["state"],"completed")
                    self.assertIn("ocean vessel",effect["result"]["matches"][0]["text"])
                future=agent_local.now()+86430
                with patch.object(agent_local,"now",return_value=future):
                    result=Agent(self.a.path).run(goal=goal,steps=4)
            self.assertEqual(result["state"],"completed",result)
        self.assertEqual(len(turns),2)
        self.assertEqual(len(self.posts),1 if expected else 0)
        print("R4_WORK",cap,race,expected,len(turns),len(self.posts),result["state"],flush=True)

    def test_two_shared_calls_choose_local_or_reproduce_old_wait(self):self.work(2)
    def test_three_shared_calls_use_semantic(self):self.work(3)
    def test_after_reservation_before_post_revalidates_shared_room(self):self.work(3,race="before")
    def test_paid_result_survives_independent_later_payer_consumption(self):self.work(3,race="after")

    def assignment(self,cap):
        from tests import test_agent_assignment as assigned
        case=setup_fixture(self,assigned.Assigned())
        approve=case.approve
        case.approve=lambda **kw:approve(allow_paid=True,**kw)
        case.prepare(calls=6,model_calls=cap)
        self.a=case.agent
        self.grant(payer="self",calls=12)
        self.a.continuation(dict(route=assigned.base.LOCAL,effort="low",steps=5,budget_micros=100000))
        item=self.file();goal=case.start();turns=[]
        expected=cap>=5 or not self.corrected
        def choose(route,prompt,**kw):
            if route==ROUTE:return assigned._native_complete(route,prompt,**kw)
            turns.append(json.loads(prompt))
            if len(turns)==1:return self.choose_file(item,kw["functions"],expected)
            result=turns[-1]["previous_local_results"][agent_files.NAME]["result"]
            self.assertIn("ocean vessel",result["matches"][0]["text"])
            return assigned.task_update("Checked the exact local file span."),(30,8)
        case.model.side_effect=choose
        for _ in range(5):
            state=case.wake()
            if state in ("waiting","completed","held","unknown","failed"):break
        task=case.history()["task"]["state"]
        self.assertEqual(len(self.posts),1 if expected else 0)
        self.assertEqual(task,"working" if cap==4 and not self.corrected else "submitted")
        self.assertEqual(case.model.call_count,5 if cap>=5 else 4)
        print("R4_ASSIGNMENT",cap,expected,len(self.posts),case.model.call_count,task,flush=True)
    def test_signed_assignment_four_shared_calls(self):self.assignment(4)
    def test_signed_assignment_five_shared_calls(self):self.assignment(5)

    def mail(self,cap,group):
        from studio import agent_arrival_mail as mail,org_store
        from tests.test_agent_worker_mail import IndependentMail
        from tests.test_agent_shared_documents import Documents,ORIGIN
        f=setup_fixture(self,IndependentMail())
        send=f.place(ORIGIN);self.a=f.a
        route="llama:test";self.configure(route,cap,payer="self");self.a.prefer(route)
        self.a.continuation(dict(route=route,effort="low",steps=8,budget_micros=100000))
        self.a.memory(enabled=True)
        self.team=f.p
        Documents._owner(self)
        room=f.owner("create_group",title="Review group",members=["coordinator",f.member])["group_id"] if group else None
        raw=b"Original exact shared file. ocean vessel"
        item=Documents._body(self,raw,"Review.txt")
        Documents._send_owner(self,"upload",item)
        with self.team.db() as db:version=org_store.settings(db)["version"]
        data=dict(body="Find the relevant phrase in this attachment.",version=version,request_id="r4-room-file",media=[item["id"]])
        if group:data.update(group_id=room,revision=1,body="@Leo Grey "+data["body"])
        else:data["member_id"]=f.member
        event=Documents._send_owner(self,"group-message" if group else "message",data)["event_id"]
        real=agent_models.complete;turns=[];expected=cap>=4 or not self.corrected
        def model(selected,prompt,**kw):
            if selected==ROUTE:return real(selected,prompt,**kw)
            self.assertEqual(selected,route)
            packet=json.loads(prompt);turns.append(packet)
            if len(turns)<=2:self.assertNotIn(raw.decode(),prompt)
            if len(turns)==1:
                self.assertIn("import_shared_file",actual_functions(kw))
                return agent_models.NativeTurn("",dict(id="import-file",name="import_shared_file",
                    arguments=dict(slot=0,sha256=item["sha256"]))),(30,8)
            if len(turns)==2:
                return self.choose_file(packet["local_history"]["imported_file"],kw["functions"],expected)
            result=packet["previous_local_results"][agent_files.NAME]["result"]
            self.assertIn("ocean vessel",result["matches"][0]["text"])
            return agent_models.NativeTurn("Reviewed the relevant local span."),(30,8)
        with patch.object(agent_models,"complete",side_effect=model):
            def poll():return mail.run_one(Agent(self.a.path),send,automatic=True,mail_tools=True,decide=True)
            self.assertEqual(poll()["state"],"ready")
            self.assertEqual(poll()["state"],"ready")
            if cap==3 and not self.corrected:
                for _ in range(3):
                    self.assertIn(poll()["state"],("held","waiting","ready"))
                    self.assertEqual(len(turns),2)
                self.assertFalse([r for r in self.team.sent if r["action"]=="deliver"])
                self.assertEqual(len(self.posts),1)
                self.team.now+=86430
                self.assertEqual(poll()["state"],"delivered")
            else:self.assertEqual(poll()["state"],"delivered")
        deliveries=[r["data"] for r in self.team.sent if r["action"]=="deliver"]
        self.assertEqual(len(deliveries),1)
        self.assertEqual(deliveries[0]["event"],event)
        self.assertEqual(deliveries[0]["body"],"Reviewed the relevant local span.")
        self.assertEqual(len(turns),3)
        self.assertEqual(len(self.posts),1 if expected else 0)
        print("R4_SIGNED_ATTACHMENT",group,cap,expected,len(self.posts),len(deliveries),flush=True)
    def test_dm_three_shared_calls(self):self.mail(3,False)
    def test_group_three_shared_calls(self):self.mail(3,True)
    def test_dm_four_shared_calls(self):self.mail(4,False)
    def test_group_four_shared_calls(self):self.mail(4,True)
