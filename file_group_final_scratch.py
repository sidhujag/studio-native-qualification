"""Real signed group and peer native file effects, with or without memory."""
import json
from studio import agent_files,agent_arrival as wire,agent_store
from studio.agent import Agent
from tests.test_agent_files import args,ROUTE
from tests.test_agent_native_conversation import Conversations

class FileGroup(Conversations):
    def test_native_group_and_peer_file_creation_stays_private(self):
        from studio import agent_arrival_mail as mail
        for kind in ("group","handoff"):
            for memory in (False,True):
                with self.subTest(kind=kind,memory=memory):
                    f=self.fresh(kind,memory=memory)
                    f.agent.continuation(dict(route=ROUTE,effort="low",steps=4,budget_micros=0))
                    private="Private "+kind+" work product."
                    rounds=[]
                    def choose(payload,functions):
                        value=payload["messages"][-1]["content"]
                        self.assertIn(agent_files.NAME,functions)
                        if not rounds:
                            rounds.append(value)
                            return "",[(agent_files.NAME,args("create",name="draft.txt",text=private))]
                        body=json.loads(value)
                        rounds.append(body)
                        item=body["previous_local_results"][agent_files.NAME]["result"]
                        self.assertNotIn(private,json.dumps(body))
                        return "Draft saved.",[]
                    packets=self.complete(f,choose)
                    def transport(packet):
                        req=wire._verify(packet["public_key"],b"request",packet)
                        if req["action"]=="poll" and "groups_after" in req["data"] and kind!="group":
                            return wire._signed(f.signer,b"reply",dict(request=agent_store.digest(packet),id=1,
                                state="placed",member=f.scope[2],result=dict(enabled=True,messages=[],contacts=[])))
                        return f.send(packet)
                    state=mail.idle(Agent(f.agent.path),transport,mail_tools=True)
                    self.assertFalse(f.delivered)
                    if memory:
                        self.assertEqual(state,"ready")
                        self.assertIn(mail.idle(Agent(f.agent.path),transport,mail_tools=True),("answered","completed"))
                        self.assertEqual(len(packets),2)
                    else:
                        self.assertEqual(state,"failed")
                        self.assertIn(mail.idle(Agent(f.agent.path),transport,mail_tools=True),("held","inactive"))
                        self.assertEqual(len(packets),1)
                        self.assertFalse(f.delivered)
                    self.assertNotIn(private,str(f.requests))
                    self.assertNotIn(private,str(f.delivered))
                    item,=f.agent.file("list")["files"]
                    self.assertEqual(f.agent.file("read",id=item["id"],sha256=item["sha256"])["text"],private)
