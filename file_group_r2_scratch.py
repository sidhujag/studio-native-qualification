"""Additional real native group and peer file worker controls."""
import json
from studio import agent_files
from studio.agent import Agent
from tests.test_agent_files import args,ROUTE
from tests.test_agent_native_conversation import Conversations

class FileGroup(Conversations):
    def test_native_group_and_peer_file_creation_stays_private(self):
        from studio import agent_arrival_mail as mail
        for kind in ("group","handoff"):
            with self.subTest(kind=kind):
                f=self.fresh(kind,memory=False)
                f.agent.continuation(dict(route=ROUTE,effort="low",steps=4,budget_micros=0))
                private="Private "+kind+" work product."
                rounds=[]
                def choose(payload,functions):
                    value=payload["messages"][-1]["content"]
                    print("FILE_GROUP_WIRE",kind,type(value).__name__,sorted(functions),flush=True)
                    try:
                        body=json.loads(value)
                        self.assertIn(agent_files.NAME,functions)
                    except BaseException as error:
                        print("FILE_GROUP_FIXTURE_ERROR",kind,type(error).__name__,str(error),flush=True)
                        raise
                    rounds.append(body)
                    if len(rounds)==1:
                        return "",[(agent_files.NAME,args("create",name="draft.txt",text=private))]
                    item=body["previous_local_results"][agent_files.NAME]["result"]
                    self.assertNotIn(private,json.dumps(body))
                    return "Saved "+item["id"],[]
                packets=self.complete(f,choose)
                state=mail.idle(Agent(f.agent.path),f.send,mail_tools=True)
                if state!="ready":
                    with f.agent.store() as db:
                        print("FILE_GROUP_STATE",kind,state,[tuple(r) for r in db.execute("SELECT state,reason FROM agent_model_runs")],flush=True)
                self.assertEqual(state,"ready")
                self.assertFalse(f.delivered)
                self.assertIn(mail.idle(Agent(f.agent.path),f.send,mail_tools=True),("answered","completed"))
                self.assertEqual(len(packets),2)
                self.assertNotIn(private,str(f.requests))
                self.assertNotIn(private,str(f.delivered))
                item,=f.agent.file("list")["files"]
                self.assertEqual(f.agent.file("read",id=item["id"],sha256=item["sha256"])["text"],private)
