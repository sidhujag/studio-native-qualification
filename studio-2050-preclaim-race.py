"""Actual ordinary reply interruption between refreshed selection and first goal claim."""
from unittest.mock import Mock,patch
from studio import agent_arrival_mail,agent_inference as ai,agent_models,cloud_usage
from studio.agent import Agent
from tests.test_agent_native_conversation import Conversations

class ClaimRace(Conversations):
    def interrupted_claim(self,kind,revoked):
        f=self.fresh(kind,memory=False)
        f.msg["body"]=f.rows[-1]["text"]="Which number was confirmed? Number 51."
        usual=("openai:usual","low")
        other=("anthropic:claude-sonnet-4-6","high")
        self.enterContext(patch.dict("os.environ",MAIL_TEST_KEY="synthetic-default",MAIL_OTHER_KEY="synthetic-selected"))
        def grant(db,pair):
            route,effort=pair
            ai.grant(db,f.agent.actor,route=route,payer="demo",private=True,calls=20,
                efforts=[effort],budget_micros=5000,
                input_rate=10000 if pair==usual else 2,output_rate=10000 if pair==usual else 4,
                key_env="MAIL_TEST_KEY" if pair==usual else "MAIL_OTHER_KEY")
        with f.agent.store(write=True) as db:
            grant(db,usual)
            grant(db,other)
            ai.grant(db,f.agent.actor,route="llama:local",payer="demo",private=True,calls=20,
                     efforts=["low"],budget_micros=5000)
        f.agent.prefer(usual[0],effort=usual[1])
        policy=Mock(return_value=other)
        f.model.side_effect=None
        f.model.return_value=agent_models.NativeTurn("Confirmed."),cloud_usage.Usage((12,4),{},cost_micros=6)
        original=Agent.goal
        goals=[]
        def interrupt(agent,*args,**kwargs):
            goal=original(agent,*args,**kwargs)
            if not goals:
                goals.append(goal)
                if revoked:
                    with agent.store(write=True) as db:
                        ai.revoke(db,agent.actor,route=other[0])
                else:
                    agent.pause()
            return goal
        with patch.object(Agent,"goal",interrupt):
            first=agent_arrival_mail.run_one(f.agent,f.send,automatic=True,mail_tools=True,mail_policy=policy)
        self.assertEqual(len(goals),1)
        self.assertIn(first["state"],("held","paused"))
        policy.assert_called_once()
        f.model.assert_not_called()
        self.assertFalse(f.delivered)
        with f.agent.store(write=True) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM agent_model_runs").fetchone()[0],0)
            row=db.execute("SELECT state,phase,step FROM goals WHERE id=?",(goals[0],)).fetchone()
            self.assertEqual(tuple(row),("route_check","answer",0))
            self.assertFalse(db.execute("SELECT 1 FROM sqlite_master WHERE name='arrival_choices'").fetchone()
                and db.execute("SELECT 1 FROM arrival_choices WHERE goal=?",(goals[0],)).fetchone())
            if revoked:grant(db,other)
        cold=Agent(f.agent.path)
        if not revoked:cold.resume()
        result=agent_arrival_mail.run_one(cold,f.send,automatic=True,mail_tools=True,mail_policy=policy)
        print("CLAIM_RACE",kind,revoked,first,result,"policy",policy.call_count,
              "route",f.model.call_args.args[0] if f.model.call_count else None,flush=True)
        self.assertEqual(policy.call_count,2)
        self.assertEqual((result["state"],result.get("goal")),("delivered",goals[0]))
        self.assertEqual(f.model.call_count,1)
        self.assertEqual((f.model.call_args.args[0],f.model.call_args.kwargs["effort"]),other)
        self.assertEqual([m["text"] for m in f.delivered],["Confirmed."])

    def test_peer_pause_after_goal(self):self.interrupted_claim("handoff",False)
    def test_group_pause_after_goal(self):self.interrupted_claim("group",False)
    def test_peer_revoke_after_goal(self):self.interrupted_claim("handoff",True)
    def test_group_revoke_after_goal(self):self.interrupted_claim("group",True)
