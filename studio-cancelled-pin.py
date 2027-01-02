"""Cold regrant after a cancelled but confirmed paid local response."""
from unittest.mock import patch
from studio import agent_arrival as wire,agent_arrival_mail as mail,agent_inference as ai,agent_models,agent_store,cloud_usage
from studio.agent import Agent
from tests.test_agent_native_conversation import Conversations

class CancelledPin(Conversations):
    def cold_regrant(self,*,pause):
        f=self.fresh("message",memory=False)
        route="openai:guide-recovery"
        self.enterContext(patch.dict("os.environ",TEST_GUIDE_MODEL="synthetic-local-fixture-only"))
        def grant():
            with f.agent.store(write=True) as db:
                ai.grant(db,f.agent.actor,route=route,payer="demo",key_env="TEST_GUIDE_MODEL",
                    private=True,calls=10,input_rate=1000,output_rate=1,budget_micros=100000)
        grant()
        f.agent.prefer(route)
        usage=cloud_usage.Usage((11,3),{},cost_micros=25)
        first=f.msg
        second=dict(first,id=26,body="Can you confirm?",source="c"*64,
                    observation=dict(first["observation"],at=1800000026))
        active=[first]
        def signed(packet):
            req=wire._verify(packet["public_key"],b"request",packet)
            data=req["data"]
            if req["action"]=="poll":
                items=[m for m in active if not data.get("event") or m["id"]==data["event"]]
                if "groups_after" in data:items=[]
                result=dict(enabled=True,messages=items,private_text=[m["id"] for m in items],contacts=[])
            elif req["action"]=="deliver":
                self.assertEqual((data["event"],data["source"]),(second["id"],second["source"]))
                item=f.event(27,"progress","dm:worker","worker","Rae","Rae",data["body"],reply_to=data["event"])
                f.delivered.append(item)
                active.remove(second)
                result=dict(state="delivered",event=item["id"],observation=item)
            else:return f.send(packet)
            return wire._signed(f.signer,b"reply",dict(request=agent_store.digest(packet),id=1,
                state="placed",member=f.scope[2],result=result))
        calls=[]
        def model(*args,**kw):
            calls.append(args[0])
            if len(calls)==1:
                if pause:f.agent.pause()
                else:f.agent.resume(recover=True)
                call=dict(id="retired-file",name="local_file",arguments=dict(action="create",name="Retired.txt",
                    id="",sha256="",offset=0,text="A cancelled local effect."))
                return agent_models.NativeTurn("",call),usage
            return agent_models.NativeTurn("A considered result."),usage
        def wake():
            return mail.run_one(Agent(f.agent.path),signed,automatic=True)
        with patch.object(agent_models,"complete",side_effect=model):
            initial=wake()
            self.assertNotIn(initial["state"],("unknown","delivered","completed"))
            goal=initial["goal"]
            cold=Agent(f.agent.path)
            with cold.store() as db:
                old,=db.execute("SELECT request_id FROM agent_model_runs").fetchone()
                saved=ai.receipt(db,cold.actor,old)
                self.assertEqual((saved["state"],saved["cost_micros"],saved["local_results"]["local_file"]),
                    ("completed",25,{"ok":False}))
                self.assertFalse(agent_store.has_table(db,"arrival_choices") and db.execute(
                    "SELECT 1 FROM arrival_choices WHERE goal=?",(goal,)).fetchone())
            if pause:cold.resume()
            grant()  # Same terms, explicitly new grant generation.
            retired=wake()
            with cold.store() as db:
                pin=db.execute("SELECT generation FROM arrival_choices WHERE goal=?",(goal,)).fetchone() if agent_store.has_table(db,"arrival_choices") else None
            print("CANCELLED_PIN_REGRANT",pause,"retired",retired,"pin",bool(pin),"calls",len(calls),flush=True)
            self.assertEqual((retired["state"],retired.get("goal")),("held",goal))
            self.assertIsNone(pin)
            self.assertEqual(len(calls),1)
            active.append(second)
            later=wake()
            self.assertEqual((later["state"],later["event"]),("delivered",26))
            self.assertEqual(len(calls),2)
        with cold.store() as db:
            self.assertEqual(ai.receipt(db,cold.actor,old),saved)
            self.assertEqual(db.execute("SELECT step FROM goals WHERE id=?",(goal,)).fetchone()[0],0)
            self.assertFalse(agent_store.has_table(db,"actor_files"))
            self.assertEqual([r[0] for r in db.execute("SELECT cost FROM agent_model_runs ORDER BY rowid")],[25,25])
        self.assertEqual(len(f.delivered),1)

    def test_cancelled_pause_cannot_repin_after_regrant(self):self.cold_regrant(pause=True)
    def test_cancelled_lease_cannot_repin_after_regrant(self):self.cold_regrant(pause=False)
