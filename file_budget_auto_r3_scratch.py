"""Preserve original low-balance cap and expose actual file-tool quote cost."""
import json
from unittest.mock import patch
from studio import agent_inference as ai, agent_models, cloud_usage, agent_arrival_mail, agent_arrival as wire, agent_store
from studio.agent import Agent
from tests.test_agent_native_conversation import Conversations

class Budget(Conversations):
    def test_original_owner_cap_and_actual_file_menu_quote(self):
        f=self.fresh(memory=False)
        f.msg.update(body="Which batch was tested?",recipient_rank="coordinator",reply_card="b"*64)
        f.rows[-1]["text"]=f.msg["body"]
        route="openai:quick"
        self.enterContext(patch.dict("os.environ",TEST_MAIL_MODEL="synthetic-local-fixture-only"))
        f.model.side_effect=None
        f.model.return_value=agent_models.NativeTurn("Amber."),cloud_usage.Usage((32,11),{},cost_micros=40)
        trace=[]
        original=ai._allowance
        def measured(option,window,inputs,outputs):
            result=original(option,window,inputs,outputs)
            if option["route"]==route:
                row=(option["budget_micros"],inputs,outputs,result["reserve_micros"],result["affordable"])
                if row not in trace:
                    trace.append(row)
            return result
        self.enterContext(patch.object(ai,"_allowance",side_effect=measured))
        def transport(packet):
            req=wire._verify(packet["public_key"],b"request",packet)
            if req["action"]=="poll" and "groups_after" in req["data"]:
                return wire._signed(f.signer,b"reply",dict(request=agent_store.digest(packet),id=1,
                    state="placed",member=f.scope[2],result=dict(enabled=True,messages=[],contacts=[])))
            return f.send(packet)
        def wake():
            return agent_arrival_mail.run_one(Agent(f.agent.path),transport,mail_tools=True,apps=True,automatic=True)["state"]
        def grant(cap):
            with f.agent.store(write=True) as db:
                ai.grant(db,f.agent.actor,route=route,payer="demo",key_env="TEST_MAIL_MODEL",
                         private=True,efforts=["low"],calls=50,input_rate=20,output_rate=20,budget_micros=cap)
        grant(80)
        f.agent.prefer(route,effort="low")
        self.assertEqual(wake(),"held")
        f.model.assert_not_called()
        self.assertFalse(f.delivered)
        grant(134)
        state=wake()
        self.assertEqual(state,"delivered")
        original_state=state
        if state=="held":
            f.model.assert_not_called()
            self.assertFalse(f.delivered)
            candidates=[x for x in trace if x[0]==134 and x[2]>=16]
            self.assertTrue(candidates,trace)
            floor=max((inputs+16)*20+999 for _,inputs,_,_,_ in candidates)//1000
            # Same actual measured input, not an invented allowance.
            # Use sufficient full quote to test the exact schema and charge.
            full=max((inputs+1024)*20+999 for _,inputs,_,_,_ in candidates)//1000
            grant(full)
            self.assertEqual(wake(),"delivered")
        self.assertEqual(wake(),"idle")
        f.model.assert_called_once()
        self.assertEqual(len(f.delivered),1)
        _,prompt=f.model.call_args.args
        options=f.model.call_args.kwargs
        tools=options["functions"]
        self.assertEqual({t["name"] for t in tools},{"read_worklog","read_task","read_studio_history",
            "search_conversations","read_conversation","search_apps","read_app_updates","reply_card","local_file"})
        self.assertTrue(all(t["strict"] for t in tools))
        payload=json.dumps([prompt,options["instructions"],tools],ensure_ascii=False,separators=(",",":"))
        with f.agent.store() as db:
            row,=db.execute("SELECT reserve,cost FROM agent_model_runs")
        self.assertEqual(row["cost"],40)
        self.assertEqual(row["reserve"],((len(payload.encode())+512+options["limit"])*20+999)//1000)
        self.assertLessEqual(row["reserve"],134)
        self.assertLess(options["limit"],1024)
        self.assertGreaterEqual(options["limit"],16)
        print("AUTOMATIC_FILE_MENU_QUOTE",json.dumps(dict(state_at_134=original_state,trace=trace,actual_input=len(payload.encode())+512,
             output=options["limit"],reserve=row["reserve"],cost=row["cost"])),flush=True)
