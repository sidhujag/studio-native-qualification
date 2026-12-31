# Exact current base e3f734d8e0990c263a30bf4ea8d1a402fea67762
# Source studio/agent_inference.py 71512f1b28ee24ca40a5cd20f91103e34f15525b
# Fixture tests/test_agent_decisions.py af2dcce98fed7cdfcfd20026d08dd7932b698778
import pathlib,sys
root=pathlib.Path(sys.argv[1])
p=root/'tests/test_agent_decisions.py'
s=p.read_text()
marker="    def test_exact_approved_question_only_no_sync_and_lost_checkpoint(self):"
fixture="    def test_available_peer_does_not_remove_private_actor_context(self):\n        contacts = self.connect()\n        self.a.memory(enabled=True, profile=\"Fictional local preferences for this agent.\")\n        observed = []\n        profile = \"Fictional local preferences for this agent.\"\n\n        def packet():\n            return json.loads(self.llama.request.call_args.kwargs[\"body\"])\n\n        for offered in ({}, contacts):\n            goal = self.a.goal(OBJECTIVE, text=LOG)\n            self.reply(\"answer\", \"The package was stdio.\")\n            result = self.decide(goal, contacts=offered)\n            self.assertEqual(result[\"state\"], \"completed\", result)\n            body = packet()\n            visible = json.dumps(body, ensure_ascii=False)\n            functions = [item[\"function\"][\"name\"] for item in body.get(\"tools\", ())]\n            observed.append((profile in visible, \"actor_local_activity\" in visible,\n                             \"remaining_calls\" in visible, \"write_notepad\" in functions))\n            self.assertEqual(\"ask:coordinator\" in visible, bool(offered))\n            self.assertNotIn(\"Which example may I share?\", visible)\n            self.assertNotIn(\"ask:marketing\", visible)\n            self.assertFalse(self.a.outbox())\n\n        goal = self.a.goal(OBJECTIVE, text=LOG)\n        self.reply(\"ask:coordinator\", \"Fictional private commentary, never the approved question.\")\n        with patch.object(agent_relay, \"send\", side_effect=AssertionError(\"No automatic send.\")):\n            result = self.decide(goal, contacts=contacts)\n            self.assertEqual(result[\"state\"], \"queued\", result)\n            body = packet()\n            visible = json.dumps(body, ensure_ascii=False)\n            functions = [item[\"function\"][\"name\"] for item in body.get(\"tools\", ())]\n            observed.append((profile in visible, \"actor_local_activity\" in visible,\n                             \"remaining_calls\" in visible, \"write_notepad\" in functions))\n            entry, = self.a.outbox()\n            self.assertEqual((entry[\"text\"], entry[\"state\"]), (contacts[\"coordinator\"], \"queued\"))\n            self.assertNotIn(profile, entry[\"text\"])\n            self.assertEqual(self.decide(goal, contacts=contacts), result)\n        self.assertEqual(self.llama.request.call_count, 3)\n        self.assertEqual(observed, [(True, True, True, True)] * 3)\n\n"
assert s.count(marker)==1
p.write_text(s.replace(marker,fixture+marker))
if sys.argv[2]=='candidate':
 p=root/'studio/agent_inference.py';s=p.read_text()
 old="    memory_route=\"\" if tools or delegate else preview[\"route\"]"
 new="    memory_route=\"\" if personal is None and (tools or delegate) else preview[\"route\"]"
 assert s.count(old)==1
 p.write_text(s.replace(old,new))
