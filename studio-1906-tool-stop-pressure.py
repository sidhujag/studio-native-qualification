"""Exact provider tool-stop preambles and malformed-only tool attempts."""
import json
from unittest import TestCase

from studio import agent_arrival_mail as mail, agent_models, agent_reminders
from studio.agent import Agent
from tests import test_agent_owner_unified as owner
from tests.borrowed_fixture import setup_fixture

PROSE="The north gate opens at nine. I have set the reminder."
TOOL=dict(name="schedule_reminder",parameters=dict(type="object",properties=dict(
    at=dict(type="integer"),reason=dict(type="string")),required=["at","reason"],additionalProperties=False))

def parsed(provider,words,args,functions):
    if provider=="openai":
        output=([dict(type="message",role="assistant",status="completed",content=[
            dict(type="output_text",text=words)])] if words else [])
        output.append(dict(type="function_call",status="completed",call_id="timer",name="schedule_reminder",
                           arguments=json.dumps(args)))
        return agent_models._openai_native(output,functions)
    if provider=="anthropic":
        content=[dict(type="text",text=words)] if words else []
        content.append(dict(type="tool_use",id="timer",name="schedule_reminder",input=args))
        return agent_models._generated_native(dict(type="message",role="assistant",stop_reason="tool_use",
            content=content),provider,functions)
    message=dict(role="assistant",content=words,tool_calls=[dict(id="timer",type="function",
        function=dict(name="schedule_reminder",arguments=json.dumps(args)))])
    return agent_models._generated_native(dict(choices=[dict(finish_reason="tool_calls",message=message)]),
                                           provider,functions)

class ToolStopPressure(TestCase):
    def test_actual_provider_tool_stops_with_prose_finish_after_result(self):
        for provider in ("openai","anthropic","llama"):
            for bad in (False,True):
                with self.subTest(provider=provider,bad=bad):
                    f=setup_fixture(self,owner.OwnerUnified())
                    f.hide_anchor=True
                    f.agent.continuation(dict(route=owner.ROUTE,effort="low",steps=4,budget_micros=0))
                    prompts=[]
                    def complete(route,prompt,**kw):
                        prompts.append(json.loads(prompt))
                        if len(prompts)==1:
                            args=dict(reason="Private fixture") if bad else dict(at=1,reason="Private fixture")
                            return parsed(provider,"" if bad else PROSE,args,kw["functions"]),(30,8)
                        self.assertEqual(prompts[-1]["previous_local_results"],dict(schedule_reminder=dict(ok=False)))
                        return agent_models.NativeTurn("The reminder was not set."),(30,8)
                    f.model.side_effect=complete
                    def wake():
                        return mail.run_one(Agent(f.agent.path),f.send,automatic=True,mail_tools=True,decide=True)["state"]
                    self.assertEqual(wake(),"ready")
                    self.assertEqual(f.delivered,[])
                    self.assertEqual(f.model.call_count,1)
                    with f.agent.store() as db:
                        self.assertFalse(agent_reminders.pending(db))
                        from studio import agent_inference
                        key,=db.execute("SELECT request_id FROM agent_model_runs WHERE request_id GLOB 'mail-choose:*'").fetchone()
                        self.assertEqual(agent_inference.receipt(db,f.agent.actor,key)["local_results"],dict(schedule_reminder=dict(ok=False)))
                    self.assertEqual(wake(),"delivered")
                    self.assertEqual([r["text"] for r in f.delivered],["The reminder was not set."])
                    self.assertEqual(f.model.call_count,2)
                    self.assertNotIn(PROSE,str(f.requests))
                    self.assertNotIn("Private fixture",str(f.requests))
                    print("TOOL_STOP_HONEST",provider,bad,"one natural final",flush=True)
    def test_malformed_only_tool_stop_is_retained_as_an_attempt(self):
        for provider in ("openai","anthropic","llama"):
            with self.subTest(provider=provider):
                turn=parsed(provider,"",dict(reason="Rejected private fixture"),(TOOL,))
                self.assertFalse(turn.call)
                self.assertEqual(turn.text,"")
                self.assertEqual(turn.rejected,("schedule_reminder",))
                self.assertNotIn("Rejected private fixture",str(turn))
                print("MALFORMED_TOOL_STOP_RETAINED",provider,flush=True)
