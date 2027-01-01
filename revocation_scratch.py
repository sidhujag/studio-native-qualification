"""Isolated signed revocation-during-result scheduling witness (no external provider)."""
from studio import agent_messages
from studio import agent_arrival as wire, agent_arrival_mail as mail, agent_inference as ai
from studio.agent import Agent
from tests.test_agent_resource_reports import ServiceReceipts, owner

class RevocationDuringRead(ServiceReceipts):
    def witness(self, state):
        f=self.f
        read=self.service(None,dict(id=7,state=state,response=dict(body=f.provider_body)),calls=3)
        self.assertEqual(self.wake(read),"waiting")
        calls=[]
        def revoked(packet):
            req=wire._verify(packet["public_key"],b"request",packet)
            reply=read(packet)
            if req["action"]=="resource":
                action=req["data"]["action"]
                calls.append(action)
                self.assertEqual(action,"result")
                self.assertEqual(len(calls),1)
                agent=Agent(f.agent.path)
                with agent.store(write=True) as db:
                    ai.revoke(db,agent.actor,owner.ROUTE)
                    ai.grant(db,agent.actor,route=owner.ROUTE,private=True,calls=3,payer="own")
            return reply
        retired=self.wake(revoked)
        self.assertIn(retired,("held","inactive"))
        self.assertEqual((calls,f.model.call_count,f.delivered),(["result"],2,[]))
        page=agent_messages.poll(Agent(f.agent.path),revoked,operator=True)
        self.assertNotIn(f.provider_body,str(page))
        self.assertNotIn("unfinished_replies",page["result"])
        fresh=self.other_mail(revoked)
        settled=self.wake(fresh)
        self.assertIn(settled,("held","inactive"))
        self.assertEqual((calls,f.model.call_count,len(f.delivered)),(["result"],3,1))
        page=agent_messages.poll(Agent(f.agent.path),fresh,operator=True)
        self.assertNotIn(f.provider_body,str(page))
        print("REVOCATION_DURING_READ",state,"retired",retired,"later",settled,"reads",calls,"model",f.model.call_count,"fresh_replies",len(f.delivered),flush=True)
    def test_success_revoked_during_read(self):
        self.witness("succeeded")
    def test_failure_revoked_during_read(self):
        self.witness("failed")
