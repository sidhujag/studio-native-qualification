"""Actual private pre-tool prose in ordinary and structured signed replies."""
import json
from studio import agent_arrival_mail,agent_recall
from studio.agent import Agent
from tests.test_agent_native_conversation import Conversations

class Narration(Conversations):
    def check(self,kind,*,memory,tools):
        f=self.fresh(kind,memory=memory)
        private="  MAPLE-44821: I should keep the actual calibration result separate.  "
        final="The local calibration note is ready."
        turns=[]
        def choose(payload,functions):
            turns.append(payload)
            if len(turns)==1:
                return private,[("local_file",dict(action="create",name="Calibration.txt",id="",sha256="",offset=0,text="Actual private detail."))]
            return final,[]
        packets=self.complete(f,choose)
        def wake():
            return agent_arrival_mail.idle(Agent(f.agent.path),f.send,mail_tools=tools)
        self.assertEqual(wake(),"ready")
        self.assertFalse(f.delivered)
        cold=Agent(f.agent.path)
        with cold.store() as db:
            first,=db.execute("SELECT request_id,text,proposed FROM agent_model_runs").fetchall()
            ident="model:"+first["request_id"]
            source=agent_recall.exact_record(db,ident,cold,current_work=True)
            before=(first["text"],source and source.get("source_kind"))
        state=wake()
        self.assertEqual(state,"completed")
        self.assertEqual([r["text"] for r in f.delivered],[final])
        self.assertNotIn(private,str(f.requests))
        self.assertEqual(len(packets),2)
        body=json.loads(packets[1]["messages"][-1]["content"])
        prior=body.get("previous_action_text")
        print("PRIVATE_NATIVE_PRETOOL",kind,memory,tools,"stored",repr(before[0]),"source",before[1],
              "prior",prior and (prior["source_id"],repr(prior["text"])),flush=True)
        self.assertEqual(before,(private,"authored_text"))
        self.assertEqual(prior["source_id"],ident)
        self.assertEqual(prior["text"],private)
        self.assertEqual(prior["speaker"],"you")
        self.assertEqual(prior["basis"],"your past words only")
        with cold.store() as db:
            self.assertEqual(db.execute("SELECT text FROM agent_model_runs WHERE request_id=?",(first["request_id"],)).fetchone()[0],private)
    def test_plain_owner_no_memory(self):self.check("message",memory=False,tools=False)
    def test_plain_peer_no_memory(self):self.check("handoff",memory=False,tools=False)
    def test_plain_group_no_memory(self):self.check("group",memory=False,tools=False)
    def test_plain_peer_with_memory(self):self.check("handoff",memory=True,tools=False)
    def test_structured_owner_no_memory(self):self.check("message",memory=False,tools=True)
    def test_structured_group_with_memory(self):self.check("group",memory=True,tools=True)
