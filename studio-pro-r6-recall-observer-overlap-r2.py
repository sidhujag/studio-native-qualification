"""The private source must still be current after the signed visit observer."""
import asyncio
from unittest.mock import patch
from studio import agent_call_memory,agent_notepad
from tests.test_live_serial import Signed,command

OLD="Synthetic amber note, never a spoken or forwarded message."
NEW="Synthetic copper note, revised after the selected read."

class RecallOverlap(Signed):
    async def pressure(self,mode):
        agent=self.fixture.agent
        with agent.store(write=True) as db:
            agent_notepad.write(db,agent.actor,dict(text=OLD),now=100)
        self.relay.names.add("local_recall")
        self.hold="voice"
        entered=asyncio.Event()
        send=self.relay._send_recall
        async def arrive(sender,event,call,value,result):
            self.assertEqual(call,"one")
            self.assertIn(OLD,str(value))
            self.assertIn(OLD,str(event))
            entered.set()
            return await send(sender,event,call,value,result)
        self.enterContext(patch.object(self.relay,"_send_recall",side_effect=arrive))
        marker=self.relay._visit_check
        now=asyncio.get_running_loop().time()
        watcher=asyncio.create_task(self.relay._remote_authority(now+30,asyncio.Event()))
        self.relay._authority=watcher
        try:
            self.assertTrue(await asyncio.to_thread(self.entered.wait,3))
            # The first actual signed read is in flight. Other exact voice
            # reads for the selected recall are free to finish independently.
            self.hold=None
            self.socket.events.put_nowait(command("local_recall",dict(query="",cursor="",open=[agent_notepad.ID])))
            await asyncio.wait_for(entered.wait(),3)
            self.assertIs(self.relay._visit_check,marker)
            self.assertEqual(self.socket.sent,[])
            self.assertEqual(self.browser,[])
            if mode=="revised":
                with agent.store(write=True) as db:
                    agent_notepad.write(db,agent.actor,dict(text=NEW),now=101)
            elif mode=="withdrawn":
                with agent.store(write=True) as db:
                    agent_notepad.write(db,agent.actor,dict(text=""),now=101)
            self.release.set()
            await asyncio.wait_for(self.socket.continued.wait(),3)
            self.assertEqual([e["type"] for e in self.socket.sent],["response.item.create","response.create"])
            hit=self.socket.sent[0]["item"]["output"]
            expected_old=mode=="current" or not self.candidate
            self.assertEqual(OLD in hit,expected_old)
            self.assertNotIn(NEW,hit)
            if not expected_old:
                self.assertIn(agent_call_memory.RECALL_UNAVAILABLE,hit)
            self.assertEqual(self.browser,[])
            self.assertIs(self.relay._visit_check,marker)
            self.assertEqual([k for k,_ in self.signed],["voice","voice","voice"])
            self.assertEqual(len({serial for _,serial in self.signed}),1)
            print("RECALL_VISIT_OVERLAP",mode,"candidate",self.candidate,
                  "private_old",OLD in hit,"continued",self.socket.continued.is_set(),flush=True)
        finally:
            self.release.set()
            watcher.cancel()
            await asyncio.gather(watcher,return_exceptions=True)
            if not self.reader.done():self.socket.end()
            await asyncio.gather(self.reader,return_exceptions=True)

    async def test_read_current(self):await self.pressure("current")
    async def test_read_revised(self):await self.pressure("revised")
    async def test_read_withdrawn(self):await self.pressure("withdrawn")
