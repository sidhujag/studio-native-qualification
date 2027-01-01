"""Actual signed assignment and self-scheduled local reminder can author private tools."""
import json
from unittest.mock import patch
from studio import agent_models, agent_local
from studio.agent import Agent
from tests.test_agent_assignment import Assigned, native_actions, work_tool, task_update
from tests.test_agent_iterative import A, tool_options
from tests.test_agent_reminders import Reminders
from tests.test_agent_tools import module

PROGRAM = dict(name="source_prefix", purpose="Check whether the actual local source starts with an opening brace.",
    source=module("(i32.store8 (i32.const 32768) (i32.add (i32.const 48) (i32.eq (i32.load8_u (i32.const 0)) (i32.const 123)))) (i32.const 1)"),
    output_type="integer", tests=[dict(input="{x}",output=1),dict(input="other",output=0)])

def assert_private_receipts(test, agent):
    with agent.store() as db:
        rows=list(db.execute("SELECT phase FROM agent_tool_runs ORDER BY rowid"))
        test.assertEqual([r[0] for r in rows],["author","run"])
    cards=agent.inspect()["tools"]
    test.assertEqual(len(cards),1)
    test.assertEqual(cards[0]["name"],PROGRAM["name"])
    test.assertFalse(cards[0]["shared"])

class AssignmentAuthor(Assigned):
    def test_source_bound_authoring_in_actual_accepted_team_assignment(self):
        self.prepare()
        goal=self.start()
        self.assertEqual(self.w.reopen(0).run()["state"],"idle")
        seen=[]
        menus=[]
        def choose(route,prompt,**kw):
            packet=json.loads(prompt)
            actions=native_actions(kw)
            seen.append(packet)
            menus.append(actions)
            if len(seen)==1:
                if "author" not in actions:
                    return agent_models.NativeTurn("No local authoring option."),(93,17)
                self.assertFalse(packet["methods"])
                self.assertFalse(packet["input_supplied_locally"])
                self.assertTrue(packet["brief"].startswith("{"))
                return work_tool("author",PROGRAM),(93,17)
            if len(seen)==2:
                result,=packet["observations"]
                self.assertTrue(result["authored"] and result["ok"])
                self.assertEqual((result["passed"],result["total"]),(2,2))
                use,=[k for k,v in packet["methods"].items() if v["name"]==PROGRAM["name"]]
                return work_tool(use),(93,17)
            self.assertEqual(packet["observations"][-1]["value"],1)
            return task_update("Verified the local source prefix."),(93,17)
        self.model.side_effect=choose
        self.assertEqual(self.wake(),"ready")
        self.assertIn("author",menus[0],"OWNED_ITERATIVE_AUTHOR_MISSING")
        for _ in range(4):
            self.assertEqual(self.wake(),"ready")
        self.assertEqual(self.wake(),"waiting")
        self.assertEqual(len(seen),3)
        self.assertEqual((self.model.call_count,self.status()["calls"]),(5,5))
        self.assertEqual([e["step"] for e in self.history()["events"]].count("submit"),1)
        self.assertIn("Verified the local source prefix.",str(self.history()))
        self.assertNotIn(PROGRAM["source"],str(self.history()))
        assert_private_receipts(self,self.agent)

class ReminderAuthor(Reminders):
    def test_source_bound_authoring_in_actual_self_scheduled_reminder(self):
        self.a.continuation(dict(route=A,effort="low",steps=5,budget_micros=0))
        now=1800000000
        with patch.object(agent_local,"now",return_value=now) as clock:
            self.a.goal("Plan later work")
            self.provider.return_value=agent_models.NativeTurn("Scheduled.",self.call(now+60,"Inspect the pending local source.")),(30,8)
            self.assertEqual(self.a.run()["state"],"completed")
            reminder,=self.pending()
            self.assertEqual(Agent(self.path).run()["state"],"idle")
            seen=[]
            menus=[]
            def choose(route,prompt,**kw):
                packet=json.loads(prompt)
                seen.append(packet)
                menus.append(tool_options(kw,"choice"))
                if len(seen)==1:
                    if "author" not in menus[0]:
                        return self.response("answer","No local authoring option.")
                    self.assertFalse(packet["methods"])
                    self.assertFalse(packet["input_supplied_locally"])
                    self.assertIn("Your local reminder scheduled",packet["brief"])
                    self.assertIn("Inspect the pending local source.",prompt)
                    return self.response("author",PROGRAM)
                if len(seen)==2:
                    result,=packet["observations"]
                    self.assertTrue(result["authored"] and result["ok"])
                    self.assertEqual((result["passed"],result["total"]),(2,2))
                    use,=[k for k,v in packet["methods"].items() if v["name"]==PROGRAM["name"]]
                    return self.response(use)
                self.assertEqual(packet["observations"][-1]["value"],0)
                return self.response("answer","Revisited the local source.")
            self.provider.side_effect=choose
            clock.return_value=now+60
            result=Agent(self.path).run()
            self.assertIn("author",menus[0],"OWNED_ITERATIVE_AUTHOR_MISSING")
            self.assertEqual((result["goal"],result["state"],result["text"]),(reminder["id"],"completed","Revisited the local source."))
            self.assertEqual(len(seen),3)
            self.assertEqual(self.provider.call_count,4)
            self.assertFalse(self.pending())
            self.assertEqual(Agent(self.path).run()["state"],"idle")
        assert_private_receipts(self,self.a)
