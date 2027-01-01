"""Qualification-only matched signed inbox pressure. No provider network."""
import json
from unittest.mock import patch
from studio import agent_arrival_mail as mail, agent_chat, agent_mail_context
from tests.test_agent_mail_progress import MailProgress
from studio.client_dialogue import MAIL_PAGE

class Sustained(MailProgress):
    def _schedule(self, masked):
        f=self.f
        room=f.owner("create_group",title="Matched pressure",members=[f.member,"coordinator"])["group_id"]
        peer=agent_chat.Client(f.p.agent,self.send)
        channel=peer.get(room)
        long="\n".join(f"Release {m} // compiler test: {['passed','failed'][m%2]}" for m in range(71,101))
        def owner(i):
            return f.owner("group_message",group_id=room,revision=1,
                body=f"@Leo Grey Review owner item {i}?\n"+long)["event_id"]
        def post(i,body):
            return peer.post(channel,body,operation=f"pressure-{i}",mentions=[f.member])["event_id"]
        held=[owner(i) for i in range(MAIL_PAGE)] if masked else []
        held += [post(i,f"Review peer item {i}?\n"+long) for i in range(MAIL_PAGE)]
        target=post(MAIL_PAGE,"What is the release name?")
        self.grant(100)
        measurements=[]
        delivered=[]
        quote=agent_mail_context.price
        with patch.object(agent_mail_context,"price",wraps=quote) as priced:
            def wake(phase,i):
                priced.reset_mock()
                before=self.model.call_count
                result=self.wake(decide=True,mail_tools=True)
                sends=[p["data"]["event"] for p in f.p.sent if p["action"]=="deliver"]
                delivered.extend((phase,i,event) for event in sends)
                self.assertTrue(all(event==target for event in sends),(phase,i,sends))
                self.assertLessEqual(self.model.call_count-before,1)
                measurements.append(dict(phase=phase,wake=i,state=result["state"],
                    event=result.get("event"),polls=sum(p["action"]=="poll" for p in f.p.sent),
                    quotes=priced.call_count,paid=self.model.call_count-before))
                return result
            for i in range(2 if masked else 1):
                self.assertEqual(wake("initial",i+1)["state"],"held")
                self.model.assert_not_called()
            for i in range(8):
                held.append(owner(MAIL_PAGE+i))
                wake("ongoing",i+1)
            for i in range(12):
                if self.model.call_count:
                    break
                wake("recovery",i+1)
        self.assertEqual(self.model.call_count,1,"Exactly the one affordable peer request must finish.")
        self.assertEqual(len(delivered),1)
        self.assertEqual(delivered[0][2],target)
        self.assertFalse(any(event in held for _,_,event in delivered))
        self.assertEqual(len(f.runs()),1)
        print("SUSTAINED_MATCHED",json.dumps(dict(masked=masked,held=len(held),target=target,
            first_delivery=list(delivered[0][:2]),measurements=measurements,
            totals=dict(polls=sum(x["polls"] for x in measurements),
                        quotes=sum(x["quotes"] for x in measurements),
                        paid=sum(x["paid"] for x in measurements))),sort_keys=True),flush=True)

    def test_current_head_changes_each_arrival(self):
        self._schedule(False)

    def test_new_priority_behind_full_unchanged_head(self):
        self._schedule(True)
