"""Exact signed live/Meet actor file native authorization, without a provider call."""
import json
from unittest.mock import patch
from studio import agent_files,agent_arrival as wire
from tests.test_agent_files import args
from tests.test_agent_live import Live

class SignedFile(Live):
    def test_actor_file_works_on_both_current_signed_voice_visits_and_not_after_end(self):
        self.enterContext(patch.object(wire,"https",return_value=self.f.send))
        for channel in ("Studio call","Meet"):
            with self.subTest(channel=channel):
                call=self.open(channel)
                self.outside(call.ticket,state="live",seconds=0,channel=channel)
                self.assertTrue(call.current() and call.observer_current())
                self.assertEqual([f["name"] for f in call.file_tools()],[agent_files.NAME])
                text="Private synthetic "+channel+" draft."
                created=call.live_tool(agent_files.NAME,"create",json.dumps(args("create",name="notes.txt",text=text)))["result"]
                self.assertIn("id",created)
                self.assertEqual(self.agent.file("read",id=created["id"],sha256=created["sha256"])["text"],text)
                self.assertNotIn(text,str(self.f.sent))
                call.settle(dict(seconds=0),final=True)
                self.assertFalse(call.current())
                self.assertIsNone(call.live_tool(agent_files.NAME,"denied",json.dumps(args("create",name="denied.txt",text="Denied"))))
        self.assertEqual(len(self.agent.file("list")["files"]),2)
