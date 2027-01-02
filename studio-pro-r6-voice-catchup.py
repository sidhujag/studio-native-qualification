"""Real owner event pages supersede the same pending signed visit observation."""
import asyncio
from threading import Event,Lock
from unittest.mock import patch
from studio import agent_arrival,agent_messages,org_store
from tests.test_live_serial import Signed,command

class CatchupOverlap(Signed):
    async def test_three_event_pages_during_committed_tool(self):
        self.hold=None
        actor=self.grant._record["member"]
        with self.fixture.f.db() as db:
            after=db.execute("SELECT max(id) FROM org_events").fetchone()[0] or 0
            ids=[org_store.event(db,self.fixture.now,"owner","message","Current context",
                    f"Synthetic incoming source {i}.",peer=actor,notify=True) for i in range(41)]
        entered=[Event() for _ in range(4)]
        release=[Event() for _ in range(4)]
        lock=Lock()
        voice_count=0
        original=agent_arrival.https(self.fixture.cfg.origin)
        def transport(packet):
            nonlocal voice_count
            action="tool" if "tool" in packet["data"] else packet["action"]
            index=None
            if action=="voice":
                with lock:
                    index=voice_count
                    voice_count+=1
            result=original(packet)
            if index is not None and index<4:
                entered[index].set()
                if not release[index].wait(10):raise TimeoutError("Signed status response not released.")
            return result
        transport.studio_origin=original.studio_origin
        self.enterContext(patch.object(agent_arrival,"https",return_value=transport))
        sending,finished=asyncio.Event(),asyncio.Event()
        send=self.relay._send_tool
        async def observe_send(*args,**kwargs):
            sending.set()
            try:return await send(*args,**kwargs)
            finally:finished.set()
        self.enterContext(patch.object(self.relay,"_send_tool",side_effect=observe_send))
        marker=self.relay._visit_check
        now=asyncio.get_running_loop().time()
        watcher=asyncio.create_task(self.relay._remote_authority(now+30,asyncio.Event()))
        self.relay._authority=watcher
        try:
            self.assertTrue(await asyncio.to_thread(entered[0].wait,3))
            self.socket.events.put_nowait(command())
            await asyncio.wait_for(sending.wait(),3)
            self.assertEqual(self.browser,[])
            cursor=None
            seen=[]
            lengths=[]
            for i in range(3):
                self.assertTrue(await asyncio.to_thread(entered[i].wait,3))
                page=await asyncio.to_thread(agent_messages.events,self.fixture.agent,transport,
                    **(dict(cursor=cursor) if cursor else dict(after=after)))
                seen.extend(e["id"] for e in page["events"])
                lengths.append(len(page["events"]))
                self.assertEqual(page["more"],i<2)
                cursor=page["cursor"]
                self.assertEqual(self.browser,[])
                self.assertFalse(self.socket.continued.is_set())
                release[i].set()
            self.assertEqual(lengths,[20,20,1])
            self.assertEqual(seen,ids)
            if not self.candidate:
                await asyncio.wait_for(finished.wait(),3)
                self.assertNotEqual(self.relay._visit_check,marker)
                self.assertFalse(self.relay.pending)
                self.assertEqual(self.relay.seen["one"].state,"returned")
            self.assertTrue(await asyncio.to_thread(entered[3].wait,8))
            self.assertEqual(self.browser,[])
            self.assertFalse(self.socket.continued.is_set())
            release[3].set()
            if self.candidate:
                await asyncio.wait_for(self.socket.continued.wait(),3)
                self.assertIs(self.relay._visit_check,marker)
                self.assertEqual(self.browser[0],dict(type="studio.display",agent_camera=False,agent_camera_id="one"))
                self.assertEqual([e["type"] for e in self.socket.sent],["response.item.create","response.create"])
            else:
                async with asyncio.timeout(3):
                    while self.relay._visit is not True:await asyncio.sleep(0)
                self.assertEqual(self.browser,[])
                self.assertFalse(self.socket.continued.is_set())
            self.assertEqual(sum(k=="tool" for k,_ in self.signed),1)
            self.assertEqual(sum(k=="events" for k,_ in self.signed),3)
            with self.fixture.f.db() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM org_voice_tools").fetchone()[0],1)
            print("VOICE_CATCHUP_OVERLAP",self.candidate,lengths,self.signed,"display",
                  sum(e["type"]=="studio.display" for e in self.browser),"continued",self.socket.continued.is_set(),flush=True)
        finally:
            for flag in release:flag.set()
            watcher.cancel()
            await asyncio.gather(watcher,return_exceptions=True)
            if not self.reader.done():self.socket.end()
            await asyncio.gather(self.reader,return_exceptions=True)
