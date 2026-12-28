"""Actual disposable PG NOTIFY -> worker websocket -> SDK transport -> Inbox."""
import asyncio
from collections import Counter
from contextlib import nullcontext
from queue import Queue, Empty
from threading import Event
from types import SimpleNamespace
from urllib.parse import urlsplit
import time
from unittest import TestCase
from unittest.mock import patch
from starlette.websockets import WebSocket
from studio import (agent_arrival as wire, agent_cloud, agent_hiring, agent_inference,
                    agent_models, agent_online, agent_stream as stream, agent_worker,
                    client_stream as protocol, cloud_worker_stream as server, org_chat)
from tests import test_agent_hiring as hiring
from tests.activity_fixture import track_activity_reporters
from tests.borrowed_fixture import setup_fixture

class NativePeer:
    def __init__(self,service,origin):
        self.closed=Event();self.requests=Queue();self.frames=Queue();self.member=None
        self.to_server=asyncio.Queue();self.from_server=asyncio.Queue()
        self.to_server.put_nowait({'type':'websocket.connect'})
        host=urlsplit(origin).netloc.encode()
        scope=dict(type='websocket',scheme='wss',path='/api/studio',raw_path=b'/api/studio',
                   query_string=b'op=agent-stream',headers=[(b'host',host)],
                   client=('127.0.0.1',1),server=('127.0.0.1',443),subprotocols=[])
        async def outbound(event):
            self.from_server.put_nowait(event)
        socket=WebSocket(scope,self.to_server.get,outbound)
        async def serve():
            try:await server.serve(socket,lambda:service)
            finally:
                self.closed.set()
                self.from_server.put_nowait({'type':'websocket.close','code':1000})
        self.task=asyncio.create_task(serve())
    async def __aenter__(self):return self
    async def __aexit__(self,*_):await self.close()
    async def recv(self):
        while True:
            event=await self.from_server.get()
            if event['type']=='websocket.accept':continue
            if event['type']=='websocket.close':raise OSError('Native stream closed')
            raw=event['text'];self.frames.put(protocol.decode(raw));return raw
    async def send(self,raw):
        frame=protocol.decode(raw,limit=protocol.REQUEST_FRAME)
        if frame.get('type')=='proof':self.member=frame.get('member')
        if frame.get('type')=='request':self.requests.put(frame)
        await self.to_server.put({'type':'websocket.receive','text':raw})
    async def close(self):
        if not self.task.done():
            await self.to_server.put({'type':'websocket.disconnect','code':1000})
            try:await asyncio.wait_for(asyncio.shield(self.task),5)
            except TimeoutError:
                self.task.cancel();await asyncio.gather(self.task,return_exceptions=True)
                raise AssertionError('Native worker server/listener did not close')

def drain_queue(q):
    out=[]
    while True:
        try:out.append(q.get_nowait())
        except Empty:return out

class NativeWorkerNotification(TestCase):
    def test_actual_pg_group_wake_and_reconnect(self):
        f=setup_fixture(self,hiring.Hiring());cfg=f.load(max_agents=2)
        children={name:f.invite(cfg,op,dict(hiring.PROFILE,name=name))
                  for op,name in [('target','Target Analyst'),('passive','Passive Analyst')]}
        f.place()
        for a in children.values():self.assertEqual(wire.call(a,'status',{},f.send)['state'],'placed')
        slots={r['name']:r['slot'] for r in agent_hiring.summary(f.agent,cfg)['slots']}
        actors={slots[name]:a for name,a in children.items()};actors[hiring.PARENT]=f.agent
        members={slot:wire.receipt(a)['member'] for slot,a in actors.items()}
        target,passive,removed=slots['Target Analyst'],slots['Passive Analyst'],hiring.PARENT
        for a in actors.values():
            a.memory(enabled=True,profile='Keep ordinary local history.')
            with a.store(write=True) as db:
                agent_inference.grant(db,a.actor,route='llama:demo',private=True,calls=8)
            a.prefer('llama:demo')
        activity=track_activity_reporters(self)
        now=int(time.time())
        with f.db() as db:
            room=org_chat.change(db,now,dict(action='create_group',title='Actual notification room',
                               members=list(members.values())))['group_id']
            revision=db.execute('SELECT revision FROM org_chat_groups WHERE id=%s',(room,)).fetchone()[0]
            prior=org_chat.post(db,now,dict(group_id=room,revision=revision,body='Shared prior marker'),passive=True)['event_id']
        service=SimpleNamespace(swarm=SimpleNamespace(db_path=f.path,model_provider='local'),
            config=SimpleNamespace(origin=hiring.ORIGIN,deployment='test-build',encryption=None),pool=f.path.pool)
        peers=[]
        def dial(origin):
            peer=NativePeer(service,origin);peers.append(peer);return peer
        inbox=agent_online.Inbox();argv=[*actors,'--mail','--parallel','1']
        args,names,_,host=agent_worker.configuration(argv)
        def captured(slot,ids):
            with actors[slot].store() as db:
                if not db.execute("SELECT 1 FROM sqlite_master WHERE name='arrival_observations'").fetchone():return Counter()
                return Counter(r[0] for r in db.execute('SELECT event FROM arrival_observations WHERE payload IS NOT NULL') if r[0] in ids)
        def history():
            with f.db() as db:return org_chat.history(db,int(time.time()),'group:'+str(room),owner=True)['items']
        def answers(event):return [row for row in history() if row.get('reply_to')==event]
        def wait_pending(wanted,timeout=10):
            until=time.monotonic()+timeout
            while time.monotonic()<until:
                with inbox.lock:
                    if wanted<=set(inbox.pending):return
                time.sleep(.02)
            self.fail(f'actual worker notifications missing: wanted {wanted}; pending {inbox.pending}; peers {len(peers)}')
        def advance():
            if not inbox.event.is_set():return False
            pending=inbox.take()
            if not pending:return False
            states=inbox.respond(argv,pending)
            self.assertNotIn('check slot',states,(pending,states))
            return True
        def pump_until(predicate,desc,timeout=15):
            until=time.monotonic()+timeout
            while time.monotonic()<until:
                advance()
                if predicate():return
                time.sleep(.02)
            self.fail(f'{desc}; pending={inbox.pending}; peers={len(peers)}')
        def quiet(timeout=5):
            until=time.monotonic()+timeout;last=time.monotonic()
            while time.monotonic()<until:
                if advance():last=time.monotonic()
                elif time.monotonic()-last>=.5:return
                time.sleep(.02)
            self.fail('worker callbacks did not quiesce')
        def new_posts(marker):
            with f.db() as db:
                p=org_chat.post(db,int(time.time()),dict(group_id=room,revision=revision,
                    body=marker+' passive marker'),passive=True)['event_id']
                s=org_chat.post(db,int(time.time()),dict(group_id=room,revision=revision,
                    body='@Target Analyst '+marker+' confirm build.',mentions=[members[target]]))
                self.assertEqual(s['responders'],[members[target]])
            return p,s['event_id']
        def assert_exact(p,q):
            expected=Counter({p:1,q:1})
            self.assertEqual(captured(target,{p,q}),expected)
            self.assertEqual(captured(passive,{p,q}),expected)
            self.assertEqual(captured(removed,{p,q}),Counter())
            answer,=answers(q)
            self.assertEqual((answer['member_id'],answer['body'],answer['answers']),
                             (members[target],'Exact synthetic answer.',[q]))
            self.assertEqual(answers(p),[])
        with patch.object(stream,'_connect',dial),patch.object(stream,'_RETRY',.02), \
                patch.object(agent_cloud,'deployment',side_effect=lambda:nullcontext(f.fleet)), \
                patch.object(agent_models,'complete',return_value=('Exact synthetic answer.',(9,4))) as model, \
                stream.Connections(inbox.wake) as links:
            inbox.links=links
            inbox.sync(f.fleet,args,names,host);wait_pending(set(actors))
            pump_until(lambda:all(captured(slot,{prior})==Counter({prior:1}) for slot in actors),'initial history not replayed')
            quiet();model.assert_not_called()
            # Former member had actually received the earlier group. Removal is committed while all sockets live.
            with f.db() as db:
                org_chat.change(db,int(time.time()),dict(action='remove_group',group_id=room,revision=revision,members=[members[removed]]))
                revision=db.execute('SELECT revision FROM org_chat_groups WHERE id=%s',(room,)).fetchone()[0]
            quiet()
            # Clear actual observed frames only after previous messages/membership notification settled.
            for peer in peers:drain_queue(peer.frames)
            p,q=new_posts('Online');wait_pending({target,passive})
            pump_until(lambda:model.call_count==1 and bool(answers(q)) and all(captured(slot,{p,q})==Counter({p:1,q:1}) for slot in (target,passive)),'real addressed group wake not settled')
            quiet();assert_exact(p,q);model.assert_called_once()
            frames={peer.member:drain_queue(peer.frames) for peer in peers}
            for slot in (target,passive):self.assertTrue(any(frame.get('type')=='changed' and frame.get('area') in ('chat','all') for frame in frames.get(members[slot],[])),frames)
            # Disconnect all real websocket/listener tasks before the missed writes.
            old=list(peers);links.sync(f.fleet,[])
            self.assertTrue(all(peer.closed.wait(5) for peer in old));quiet()
            p2,q2=new_posts('Offline');self.assertEqual(model.call_count,1)
            self.assertFalse(captured(target,{p2,q2}));self.assertFalse(captured(passive,{p2,q2}))
            inbox.sync(f.fleet,args,names,host);wait_pending(set(actors))
            pump_until(lambda:model.call_count==2 and bool(answers(q2)) and all(captured(slot,{p2,q2})==Counter({p2:1,q2:1}) for slot in (target,passive)),'reconnect replay not settled')
            quiet();assert_exact(p2,q2);assert_exact(p,q)
            self.assertEqual(model.call_count,2)
            for prompt,marker in zip([c.args[1] for c in model.call_args_list],['Online','Offline']):self.assertIn(marker,prompt)
        self.assertTrue(all(peer.closed.wait(5) for peer in peers))
        activity.drain()
        with f.db() as db:self.assertFalse(db.execute('SELECT 1 FROM org_turns').fetchone())
