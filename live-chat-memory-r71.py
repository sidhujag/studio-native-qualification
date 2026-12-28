"""Actual signed Studio context and local renderer captions during one private call."""
import asyncio
from functools import partial
from importlib.util import find_spec
from hashlib import sha256
import json
import os
import time
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import patch
from studio import (agent_arrival, agent_arrival_mail, agent_inference, agent_messages,
                    agent_models, agent_recall, org_arrival_mail, org_arrivals, org_chat,
                    org_store, organization, client_dialogue)
from studio.agent import Agent
from tests.anam_local import local_camera_peer, until
from tests.borrowed_fixture import drain_fixture_executor
from tests.test_agent_anam import AVAILABLE
from tests import test_agent_anam_transport as renderer_fixture
from tests.test_client_turn import DATA

@skipUnless(AVAILABLE and find_spec('agents') and os.environ.get('STUDIO_TEST_RTC')=='1'
            and os.getenv('STUDIO_TEST_PG_URL'),'Requires local media and disposable PostgreSQL')
class NativeLiveChatMemory(IsolatedAsyncioTestCase):
    asyncSetUp=renderer_fixture.SignedMedia.asyncSetUp
    open=renderer_fixture.SignedMedia.open
    stop=renderer_fixture.SignedMedia.stop

    async def asyncTearDown(self):
        if hasattr(self,'pump') and not self.pump.done():await self.stop(self.pump)
        await drain_fixture_executor()

    async def test_live_group_dm_and_completed_caption_same_local_actor(self):
        from aiortc import AudioStreamTrack, VideoStreamTrack, RTCPeerConnection, RTCConfiguration, RTCSessionDescription
        self.current_private=True
        self.responses[:]=[['Hello.'],['I hear the completed observation.']]
        agent=self.worker.agent
        agent.memory(enabled=True,profile='Keep source-labelled local memory.')
        self.enterContext(patch('studio.agent_local.now',side_effect=lambda:self.worker.now))
        self.enterContext(patch.object(agent_inference,'time',NS(time=lambda:self.worker.now,
                                    sleep=time.sleep,monotonic_ns=time.monotonic_ns)))
        self.enterContext(local_camera_peer(patch))
        self.enterContext(patch('aioice.ice.get_host_addresses',return_value=['127.0.0.1']))
        self.enterContext(patch.dict(os.environ,ANAM_TURN=json.dumps(DATA)))
        packets=[]
        service=NS(config=NS(deployment='test-build'))
        def exchange(packet):
            packets.append(packet)
            with org_store.database(self.worker.f.path,write=not org_arrivals.read_only(packet)) as db:
                return org_arrivals.exchange(db,self.worker.now,packet,deployment='test-build',
                    handler=partial(org_arrival_mail.handle,service=service))
        exchange.studio_origin=self.worker.f.send.studio_origin
        self.enterContext(patch.object(agent_arrival,'https',return_value=exchange))
        def action(op,**fields):
            with self.worker.f.db() as db:version=org_store.settings(db)['version']
            self.worker.now+=1
            return organization.act(NS(db_path=self.worker.f.path,model_provider='local'),
                dict(action=op,version=version,request_id=f'active-cross-{self.worker.now}',**fields),now=self.worker.now)
        room=action('create_group',title='Active call coordination',members=[self.member])['group_id']
        def catch():
            for _ in range(20):
                try:return agent_messages.catch_up(agent,exchange)
                except (agent_arrival.Superseded,agent_arrival.StaleSequence):time.sleep(.02)
            self.fail('Signed catch-up did not regain sequence')
        browser=RTCPeerConnection(RTCConfiguration(iceServers=[])); self.addAsyncCleanup(browser.close)
        channel=browser.createDataChannel('oai-events');browser_messages=[]
        channel.on('message',lambda data:browser_messages.append(json.loads(data)))
        browser.addTrack(AudioStreamTrack());browser.addTrack(VideoStreamTrack())
        first='Larch streamed private fragment'
        actual=first+' now completed.'
        group_text='Maple signed group status is green after review.'
        dm_text='Maple owner question: what did you hear about Larch in our private call?'
        def observation(expected,speech):
            history=Agent(agent.path).history('Larch')['personal']['items']
            rows=[r for r in history if r['source']=='studio_calls' and expected in r['text']]
            if not rows:return None
            self.assertEqual(len(rows),1)
            item,=agent.open_observations([rows[0]['id']])['items']
            if item['text']!=expected or item['speech']!=speech:return None
            self.assertEqual((item['source'],item['direction'],item['audience'],item['timing']),
                             ('studio_calls','incoming','private_call','unobserved'))
            return rows[0]['id']
        async def chunk(index,text,final=False):
            await self.peer.data('speechText',message_id='active-cross-speech',role='user',content=text,
                                 content_index=index,end_of_speech=final)
        async with asyncio.timeout(35):
            await browser.setLocalDescription(await browser.createOffer())
            result=await self.open(browser.localDescription.sdp)
            self.assertEqual(result['type'],'private')
            await browser.setRemoteDescription(RTCSessionDescription(type='answer',sdp=result['sdp']))
            await self.peer.mic.get()
            await until(lambda:len(self.requests)==1 and self.live.reply.done())
            baseline=len(self.requests);self.assertFalse(self.pump.done())
            # Both changes occur after actual RTC/provider admission, not a seed snapshot.
            group=action('group_message',group_id=room,revision=1,body=group_text)['event_id']
            dm=action('message',member_id=self.member,body=dm_text)['event_id']
            await asyncio.to_thread(catch)
            with agent.store() as db:
                rows=db.execute('SELECT event FROM arrival_observations WHERE payload IS NOT NULL').fetchall()
                self.assertEqual(sum(r[0]==group for r in rows),1)
                self.assertEqual(sum(r[0]==dm for r in rows),1)
            # Actual renderer watchdog refreshes its per-turn context at <=5s.
            # Wait on exact current content, never call refresh_context directly.
            for _ in range(120):
                context=await renderer_fixture.cached_renderer_context(self.live)
                if group_text in context and dm_text in context:break
                await asyncio.sleep(.1)
            self.assertIn(group_text,context);self.assertIn(dm_text,context)
            self.assertEqual(len(self.requests),baseline);self.assertFalse(self.pump.done())
            await chunk(0,first)
            await until(lambda:observation(first,'fragment'),duration=6)
            source=observation(first,'fragment')
            with agent.store() as db:old_pin=agent_recall.record_pin(db,source,agent)
            self.assertTrue(old_pin);self.assertEqual(len(self.requests),baseline)
            await chunk(0,first) # exact duplicate
            await chunk(1,' now completed.',True)
            await chunk(1,' now completed.',True) # exact duplicate final
            await until(lambda:observation(actual,'complete'),duration=6)
            self.assertEqual(observation(actual,'complete'),source)
            with agent.store() as db:self.assertNotEqual(agent_recall.record_pin(db,source,agent),old_pin)
            await until(lambda:len(self.requests)==baseline+1,duration=6)
            request=self.requests[baseline]
            self.assertIn(actual,str(request['input']))
            self.assertIn(group_text,request['instructions']);self.assertIn(dm_text,request['instructions'])
            self.assertFalse(self.pump.done())
            # The same agent now answers the outstanding *text* DM while the renderer session remains open.
            route=self.worker.cfg.live_route;agent.prefer(route)
            def decide(selected,prompt,**kw):
                self.assertEqual(selected,route)
                visible=prompt+' '+str(kw.get('instructions',''))
                self.assertIn(actual,visible);self.assertIn(group_text,visible)
                self.assertIn(client_dialogue.MEMORY_DISCRETION,visible)
                memory=json.loads(prompt)['your_memory']['recent_observations']
                complete,=[r for r in memory if r.get('text')==actual]
                self.assertEqual((complete['source'],complete['direction'],complete['speech'],complete['audience']),
                                 ('studio_calls','incoming','complete','private_call'))
                text='I have the updated context.'
                if (kw.get('schema') or {}).get('properties'):
                    return json.dumps(dict(action='answer',text=text)),(20,15)
                return text,(20,15)
            with patch.object(agent_models,'complete',side_effect=decide) as model:
                result=await asyncio.to_thread(agent_arrival_mail.run_one,agent,exchange,route=route,automatic=True,mail_tools=True)
                self.assertEqual(result['state'],'delivered');model.assert_called_once()
            self.assertFalse(self.pump.done());self.assertEqual(len(self.requests),baseline+1)
            with self.worker.f.db() as db:
                items=org_chat.history(db,self.worker.now,'dm:'+self.member)['items']
                answer,=[r for r in items if r.get('reply_to')==dm]
                self.assertEqual(answer['body'],'I have the updated context.')
            for secret in (first,actual):
                self.assertNotIn(secret,str(browser_messages));self.assertNotIn(secret,str(self.external))
                self.assertNotIn(secret,str(packets));self.assertNotIn(secret,str(self.worker.f.sent))
            await until(lambda:channel.readyState=='open')
            channel.send(json.dumps(dict(type='session.close')))
            await until(lambda:any(e['type']=='session.closed' for e in browser_messages),duration=5)
            await browser.close();await self.pump
        self.assertEqual(observation(actual,'complete'),source)
        with agent.store() as db:
            rows=db.execute('SELECT event,role,body FROM agent_private_captions WHERE ticket=? AND body=?',
                            (self.grant.ticket,actual)).fetchall()
            self.assertEqual([tuple(r) for r in rows],[(sha256(b'user::active-cross-speech').hexdigest(),'user_complete',actual)])
            call=db.execute('SELECT state,final,seconds FROM agent_live_calls WHERE ticket=?',(self.grant.ticket,)).fetchone()
            self.assertEqual(tuple(call),('ended',1,7))
        self.peer.client.connect_async.assert_awaited_once()
