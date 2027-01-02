"""Exact signed status/app-command overlap; no live provider or real media."""
import asyncio
from threading import Event,Lock
from unittest.mock import patch
from studio import agent_arrival,org_store
from tests.test_live_serial import Signed,command

class VisitOverlap(Signed):
    async def pressure(self,mode):
        candidate=self.candidate
        self.hold="voice"
        original=agent_arrival.https(self.fixture.cfg.origin)
        tool_return,tool_release=Event(),Event()
        final_enter,final_release=Event(),Event()
        voice_count=0
        guard=Lock()
        def exchange(packet):
            nonlocal voice_count
            action="tool" if "tool" in packet["data"] else packet["action"]
            nth=0
            if action=="voice":
                with guard:
                    voice_count+=1
                    nth=voice_count
            reply=original(packet)
            if action=="tool":
                tool_return.set()
                if not tool_release.wait(5):raise TimeoutError("Tool reply not released")
            elif action=="voice" and nth==2:
                final_enter.set()
                if not final_release.wait(5):raise TimeoutError("Current status reply not released")
            return reply
        exchange.studio_origin=original.studio_origin
        self.enterContext(patch.object(agent_arrival,"https",return_value=exchange))
        entered_send,discarded=asyncio.Event(),asyncio.Event()
        send=self.relay._send_tool
        keep=self.relay._keep_tool
        async def observe_send(*args,**kw):
            entered_send.set()
            return await send(*args,**kw)
        def observe_keep(call,*args,**kw):
            result=keep(call,*args,**kw)
            if call=="one" and not result and getattr(self.relay.seen.get(call),"state",None)=="returned":
                discarded.set()
            return result
        self.enterContext(patch.object(self.relay,"_send_tool",side_effect=observe_send))
        self.enterContext(patch.object(self.relay,"_keep_tool",side_effect=observe_keep))
        marker=self.relay._visit_check
        now=asyncio.get_running_loop().time()
        refresh=asyncio.Event()
        watcher=asyncio.create_task(self.relay._remote_authority(now+30,refresh))
        self.relay._authority=watcher
        try:
            self.assertTrue(await asyncio.to_thread(self.entered.wait,3))
            # The real old signed observer response is retained on its worker.
            self.socket.events.put_nowait(command())
            self.assertTrue(await asyncio.to_thread(tool_return.wait,3))
            with self.fixture.f.db() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM org_voice_tools").fetchone()[0],1)
                if mode=="refused":
                    db.execute("UPDATE org_calls SET status='ended',live_seconds=7 WHERE ticket=%s",(self.grant.ticket,))
            self.assertEqual(self.browser,[])
            self.hold=None
            self.release.set()
            if not candidate:
                async with asyncio.timeout(3):
                    while self.relay._visit_check is marker: await asyncio.sleep(0)
                tool_release.set()
                await asyncio.wait_for(discarded.wait(),3)
                self.assertEqual(self.browser,[])
                self.assertFalse(self.socket.continued.is_set())
            else:
                self.assertTrue(await asyncio.to_thread(final_enter.wait,3))
                self.assertIs(self.relay._visit_check,marker)
                tool_release.set()
                await asyncio.wait_for(entered_send.wait(),3)
                # The actual command committed, but the retry's real signed
                # status response is still held. No output may overtake it.
                self.assertEqual(self.browser,[])
                self.assertFalse(self.socket.continued.is_set())
                if mode=="terminal":
                    self.socket.end("remote_hangup")
                    await asyncio.wait_for(self.terminal.wait(),3)
                    self.assertEqual([e["type"] for e in self.browser],["session.closed"])
                    self.assertFalse(self.socket.continued.is_set())
                final_release.set()
                if mode=="current":
                    await asyncio.wait_for(self.socket.continued.wait(),3)
                    self.assertEqual(self.browser[0],dict(type="studio.display",agent_camera=False,agent_camera_id="one"))
                    self.assertEqual([e["type"] for e in self.socket.sent],["response.item.create","response.create"])
                    self.assertIs(self.relay._visit_check,marker)
                elif mode=="refused":
                    # A genuine refusal closes the relay and cancels its watchdog.
                    # Wait for the actual terminal and worker ownership, not an
                    # artificial successful return from that cancelled task.
                    await asyncio.wait_for(self.terminal.wait(),3)
                    done,_=await asyncio.wait({watcher},timeout=3)
                    self.assertIn(watcher,done)
                    if not watcher.cancelled():self.assertIsNone(watcher.exception())
                    self.assertTrue(self.relay.authority_lost)
                    self.assertIs(self.relay._visit,False)
                    self.assertNotEqual(self.relay._visit_check,marker)
                    self.assertFalse(self.socket.continued.is_set())
                    self.assertFalse(any(e["type"]=="studio.display" for e in self.browser))
                else:
                    self.assertFalse(self.socket.continued.is_set())
            self.assertEqual(sum(k=="tool" for k,_ in self.signed),1)
            with self.fixture.f.db() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM org_voice_tools").fetchone()[0],1)
            print("CAMERA_VISIT_OVERLAP",mode,"candidate",candidate,"signed",self.signed,
                  "display",sum(e["type"]=="studio.display" for e in self.browser),
                  "continued",self.socket.continued.is_set(),flush=True)
        finally:
            self.release.set();tool_release.set();final_release.set()
            watcher.cancel()
            await asyncio.gather(watcher,return_exceptions=True)
            if not self.reader.done():self.socket.end()
            await asyncio.gather(self.reader,return_exceptions=True)

    async def test_status_conflict_current_result(self):await self.pressure("current")
    async def test_status_conflict_refused_result(self):await self.pressure("refused")
    async def test_status_conflict_terminal_result(self):await self.pressure("terminal")
