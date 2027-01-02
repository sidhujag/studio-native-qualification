"""Real owner event pages supersede the same pending signed visit observation."""
import asyncio
from threading import Event,Lock
from unittest.mock import patch
from studio import agent_arrival,agent_messages,org_store
from tests.test_live_serial import Signed,command

class CatchupOverlap(Signed):
    async def pressure(self,count,mode="current"):
        pages=(count+19)//20
        self.hold=None
        actor=self.grant._record["member"]
        with self.fixture.f.db() as db:
            after=db.execute("SELECT max(id) FROM org_events").fetchone()[0] or 0
            ids=[org_store.event(db,self.fixture.now,"owner","message","Current context",
                    f"Synthetic incoming source {i}.",peer=actor,notify=True) for i in range(count)]
        entered=[Event() for _ in range(pages+1)]
        release=[Event() for _ in range(pages+1)]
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
            if index is not None and index<=pages:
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
            for i in range(pages):
                self.assertTrue(await asyncio.to_thread(entered[i].wait,3))
                page=await asyncio.to_thread(agent_messages.events,self.fixture.agent,transport,
                    **(dict(cursor=cursor) if cursor else dict(after=after)))
                seen.extend(e["id"] for e in page["events"])
                lengths.append(len(page["events"]))
                self.assertEqual(page["more"],i+1<pages)
                cursor=page["cursor"]
                self.assertEqual(self.browser,[])
                self.assertFalse(self.socket.continued.is_set())
                if mode=="refused" and i+1==pages:
                    with self.fixture.f.db() as db:
                        db.execute("UPDATE org_calls SET status='ended',live_seconds=7 WHERE ticket=%s",(self.grant.ticket,))
                release[i].set()
            self.assertEqual(lengths,[min(20,count-i*20) for i in range(pages)])
            self.assertEqual(seen,ids)
            if not self.candidate:
                await asyncio.wait_for(finished.wait(),3)
                self.assertNotEqual(self.relay._visit_check,marker)
                self.assertFalse(self.relay.pending)
                self.assertEqual(self.relay.seen["one"].state,"returned")
            self.assertTrue(await asyncio.to_thread(entered[pages].wait,8))
            self.assertEqual(self.browser,[])
            self.assertFalse(self.socket.continued.is_set())
            release[pages].set()
            if self.candidate and mode=="refused":
                await asyncio.wait_for(self.terminal.wait(),3)
                self.assertTrue(self.relay.authority_lost)
                self.assertIs(self.relay._visit,False)
                self.assertNotEqual(self.relay._visit_check,marker)
                self.assertFalse(self.socket.continued.is_set())
                self.assertFalse(any(e["type"]=="studio.display" for e in self.browser))
            elif self.candidate:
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
            self.assertEqual(sum(k=="events" for k,_ in self.signed),pages)
            with self.fixture.f.db() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM org_voice_tools").fetchone()[0],1)
            print("VOICE_CATCHUP_OVERLAP",mode,self.candidate,lengths,self.signed,"display",
                  sum(e["type"]=="studio.display" for e in self.browser),"continued",self.socket.continued.is_set(),flush=True)
        finally:
            for flag in release:flag.set()
            watcher.cancel()
            await asyncio.gather(watcher,return_exceptions=True)
            if not self.reader.done():self.socket.end()
            await asyncio.gather(self.reader,return_exceptions=True)

    async def test_three_event_pages_during_committed_tool(self):await self.pressure(41)
    async def test_six_event_pages_during_committed_tool(self):await self.pressure(101)
    async def test_catchup_then_genuine_refusal(self):await self.pressure(41,"refused")

    async def test_same_local_sequence_rejection_is_not_progress(self):
        # A real signed page reaches Studio. Restore the original local
        # sequence to model a stale local copy of the same exact placement.
        self.hold=None
        agent=self.fixture.agent
        with agent.store() as db:
            old=db.execute("SELECT serial FROM arrival_link").fetchone()[0]
        await asyncio.to_thread(agent_messages.events,agent,agent_arrival.https(self.fixture.cfg.origin))
        with agent.store(write=True) as db:
            self.assertEqual(db.execute("SELECT serial FROM arrival_link").fetchone()[0],old+1)
            db.execute("UPDATE arrival_link SET serial=?",(old,))
        self.signed.clear()
        marker=self.relay._visit_check
        now=asyncio.get_running_loop().time()
        watcher=asyncio.create_task(self.relay._remote_authority(now+30,asyncio.Event()))
        self.relay._authority=watcher
        try:
            async with asyncio.timeout(3):
                while self.relay._visit_check is marker:await asyncio.sleep(0)
            self.assertEqual(self.signed,[("voice",old)]*(1 if self.candidate else 3))
            self.assertFalse(self.socket.continued.is_set())
            self.assertEqual(self.browser,[])
            print("VOICE_CATCHUP_OVERLAP","same-sequence",self.candidate,self.signed,flush=True)
        finally:
            watcher.cancel()
            await asyncio.gather(watcher,return_exceptions=True)
            if not self.reader.done():self.socket.end()
            await asyncio.gather(self.reader,return_exceptions=True)
