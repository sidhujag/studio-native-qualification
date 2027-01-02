"""Exact signed menu visibility: no actual embedding or provider call."""
from unittest.mock import patch
from studio import agent_files,agent_models,agent_store
from studio.agent import Agent
from tests.test_agent_semantic import SemanticFiles

class Menu(SemanticFiles):
    def check(self, *, kind, sender, memory, tools):
        from functools import partial
        from studio import agent_arrival as wire,agent_arrival_mail as mail,agent_messages
        route="llama:semantic-native"
        complete=agent_models.complete
        for kind in (kind,):
            with self.subTest(kind=kind):
                self.a=Agent.create(self.root/("menu-"+kind),"Reader")
                self.model_grant(route)
                self.grant(calls=12,peer_calls=6,peer_budget_micros=50000)
                self.a.prefer(route,effort="low")
                self.a.memory(enabled=memory)
                self.a.continuation(dict(route=route,effort="low",steps=4,budget_micros=100000))
                item=self.file()
                signer=wire.Ed25519PrivateKey.generate()
                workspace,ref,member,origin=wire._public(signer),"c"*32,"reader","https://studio.invalid:443"
                with self.a.store(write=True) as db:
                    device=wire.seed(db)
                    db.execute("""UPDATE arrival_link SET workspace=?,reference=?,origin=?,serial=1,id=1,
                        state='placed',member=?""",(workspace,ref,origin,member))
                message=dict(id=10,kind=kind,sender=sender,subject="Build check",body="Find the context.",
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
                    self.assertEqual(selected,route)
                    tool=next(f for f in kw["functions"] if f["name"]==agent_files.NAME)
                    actions=tool["parameters"]["properties"]["action"]["enum"]
                    turns.append(actions)
                    return agent_models.NativeTurn("Reviewed the request."),(30,8)
                before=len(self.posts)
                with patch.object(agent_models,"complete",side_effect=choose):
                    result=mail.run_one(Agent(self.a.path),send,automatic=True,mail_tools=tools,decide=tools)
                print("PLAIN_SEMANTIC_MENU",kind,sender,"memory",memory,"tools",tools,
                      "state",result["state"],"actions",turns,"goal",result.get("goal"),flush=True)
                self.assertEqual(result["state"],"delivered")
                self.assertEqual(len(turns),1)
                self.assertEqual(len(self.posts),before)
                self.assertEqual(len(delivered),1)
                self.assertIn("search",turns[0])
                self.assertIn("semantic",turns[0],"Compatible authorized route omitted.")

    def test_plain_owner_memory_disabled(self):self.check(kind="message",sender="owner",memory=False,tools=False)
    def test_plain_peer_memory_disabled(self):self.check(kind="message",sender="peer-alex-id",memory=False,tools=False)
    def test_plain_group_memory_disabled(self):self.check(kind="group",sender="peer-alex-id",memory=False,tools=False)
    def test_plain_peer_memory_enabled(self):self.check(kind="message",sender="peer-alex-id",memory=True,tools=False)
    def test_plain_group_memory_enabled(self):self.check(kind="group",sender="peer-alex-id",memory=True,tools=False)
    def test_structured_peer_memory_enabled(self):self.check(kind="message",sender="peer-alex-id",memory=True,tools=True)
    def test_structured_group_memory_enabled(self):self.check(kind="group",sender="peer-alex-id",memory=True,tools=True)
