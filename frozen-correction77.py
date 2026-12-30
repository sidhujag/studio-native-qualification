from tests import test_agent_resource_turn as native
from studio import agent_shared,agent_recall,agent_messages,agent_observation_turn as attention,org_store,org_chat_sources,organization
from studio.agent import Agent
from types import SimpleNamespace
import unittest,json
from unittest.mock import patch
class Owner(native.Resources):
    def sample(self,stage):
        self.assertEqual(self.h.sweep(),"idle")
        self.f.agent.memory(enabled=True)
        q=self.ask("How much capacity can we use?")
        self.intermediate_text="I will inspect the current measurement."
        self.assertEqual(self.wake(),"ready")
        def pin():
            cold=Agent(self.f.agent.path)
            with cold.store() as db:
                source=next((i["id"] for i in attention.iter_observations(db,cold,["studio_chat"]) if i["source_id"]==q),None)
                return source,agent_recall.record_pin(db,source,cold,current_work=True) if source else None
        def correct():
            before=pin()
            with self.f.db() as db: version=org_store.settings(db)['version']
            correction=organization.act(SimpleNamespace(db_path=self.f.path),dict(action='message',member_id='coordinator',version=version,request_id='corr-77',body='Please pause the capacity check.',supersedes=q),now=native.team.NOW)
            state=agent_messages.catch_up(Agent(self.f.agent.path),self.h.send)
            after=pin()
            with self.f.db() as db: replaced=org_chat_sources.replaced(db,[q])
            print("CORRECTED",stage,q,correction.get("event_id"),state,repr(replaced),bool(before[0]),bool(before[1]),bool(after[1]),before!=after,flush=True)
            self.assertTrue(replaced)
            self.assertTrue(before[1])
            self.assertNotEqual(before,after)
        use=agent_shared.use
        def invoke(*a,**kw):
            if stage=="operation":correct()
            return use(*a,**kw)
        def model(*args,**kw):
            if stage=="provider":correct()
            return self.model_answer(*args,**kw)
        if stage=="between":correct()
        self.model.side_effect=model
        with patch.object(agent_shared,'use',side_effect=invoke):
            state=self.wake()
        with self.f.db() as db: jobs=db.execute("select count(*) from org_peer_host_jobs").fetchone()[0]
        print("OUTCOME",stage,state,jobs,len(self.answers()),self.model.call_count,flush=True)
        self.assertEqual(self.answers(),[])
        self.assertEqual(jobs,1 if stage=="ordinary" else 0)
suite=unittest.TestSuite()
for phase in ['ordinary','provider','operation']:
 setattr(Owner,'check_'+phase,lambda self,p=phase:self.sample(p))
 suite.addTest(Owner('check_'+phase))
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
