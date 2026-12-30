import json,unittest
from tests.test_agent_native_mail_own_archive import Agent,OwnArchive,agent_arrival_mail,agent_shared,agent_messages,agent_models,attention,RAW
from unittest.mock import patch
class Reflection(unittest.TestCase):
 fixture=OwnArchive.fixture
 def test_reflection(self):
    f=self.fixture();f.hide_anchor=True
    source=attention.qualify("studio_chat",f.msg["id"],f.scope,{})
    entry,_=agent_shared._offer("calibrate","Calibration check",dict(kind="host"),server="Lab")
    seen=[]
    def model(route,prompt,**kw):
      seen.append(prompt)
      if len(seen)==1:
        args=dict(topic="Marigold controller calibration",insight="HARVEST-293484: I decided the calibration measurements require review.",summary="",importance="high",feeling="",performance=None,replaces=0,used=[])
        fields=next(t["parameters"]["properties"] for t in kw["functions"] if t["name"]=="remember_reflection")
        reflection=dict(id="reflect",name="remember_reflection",arguments={k:args[k] for k in fields})
        return agent_models.NativeTurn("I will inspect the resource.",(dict(id="list",name="list_resources",arguments={}),reflection)),(30,10)
      if len(seen)==2:
        self.assertIn("HARVEST-293484",prompt)
        f.agent.consume_observations([source],retain=False)
        return agent_models.NativeTurn("I selected the resource.",dict(id="resource",name="use_resource",arguments=dict(choice=entry["key"],purpose="Calibration check",arguments_json="{}"))),(30,10)
      return agent_models.NativeTurn("Done."),(30,10)
    f.model.side_effect=model
    with patch.object(agent_shared,"menu",return_value=[entry]),patch.object(agent_shared,"use",return_value=dict(state="succeeded",data=dict(body=RAW))) as use:
        first=agent_arrival_mail.idle(Agent(f.agent.path),f.send,mail_tools=True,resources=True)
        self.assertEqual(first,"ready")
        self.assertIn("HARVEST-293484",str(f.agent.reflections("Marigold")))
        second=agent_arrival_mail.idle(Agent(f.agent.path),f.send,mail_tools=True,resources=True)
        print("second",second,"seen",len(seen),"reflections",f.agent.reflections("Marigold"))
        self.assertEqual(second,"ready")
        self.assertEqual(agent_arrival_mail.idle(Agent(f.agent.path),f.send,mail_tools=True,resources=True),"completed")
        self.assertEqual(len({c.args[5] for c in use.call_args_list}),1)
    self.assertFalse(f.agent.reflections("Marigold"))
    self.assertEqual(len(f.delivered),1)
unittest.main(verbosity=2,defaultTest="Reflection")
