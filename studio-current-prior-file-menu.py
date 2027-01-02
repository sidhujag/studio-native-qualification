"""Current default worker menus versus an authorized historical Studio document."""
from base64 import b64encode
from functools import partial
from hashlib import sha256
import json
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4
from studio import (agent_arrival as wire,agent_shared_files,agent_messages,agent_mail_context,
    agent_models,agent_store,org_store,org_arrivals,org_arrival_mail,org_apps,cloud_assembly,
    cloud_apps,cloud_media,app_native,agent_context)
from tests.borrowed_fixture import setup_fixture
from tests.test_agent_live import Live

RAW=b"private-to-recipient Northstar document contents 874923."
NAME="Northstar.txt"
CHECKSUM=sha256(RAW).hexdigest()

class PriorSharedFile(TestCase):
    def setUp(self):
        self.live=setup_fixture(self,Live())
        f=self.f=self.live.f
        self.agent=self.live.agent
        self.agent.memory(enabled=True,profile="Private work context.")
        hub=org_apps.Hub(native=app_native.registry())
        service=NS(swarm=NS(db_path=f.path,model_provider="local",org_apps=hub),
            config=NS(deployment="test-build"),apps=hub,vault=NS(metadata=lambda:dict(revision=1)))
        self.enterContext(patch.object(cloud_assembly,"time",NS(time=lambda:self.live.now)))
        self.enterContext(patch.object(cloud_apps,"time",NS(time=lambda:self.live.now)))
        self.actions=[]
        def exchange(packet):
            self.actions.append(packet["action"])
            if packet["action"]=="voice":
                with org_store.database(f.path,write=not org_arrivals.read_only(packet)) as db:
                    return org_arrivals.exchange(db,self.live.now,packet,
                        handler=partial(org_arrival_mail.handle,service=service),deployment="test-build")
            if packet["action"]=="apps":
                return cloud_assembly.exchange(service,packet)
            return f.send(packet)
        exchange.studio_origin=f.send.studio_origin
        self.transport=exchange
        self.enterContext(patch.object(wire,"https",return_value=exchange))
        self.agent.continuation(dict(route=self.live.cfg.live_route,effort="low",steps=16,
            budget_micros=100000,studio_actions=["apps"]))
        self.agent.prefer(self.live.cfg.live_route)
        actor=wire.receipt(self.agent)["member"]
        self.key=str(uuid4())
        with f.db() as db:
            cloud_media.upload_document(db,dict(id=self.key,part=0,data=b64encode(RAW).decode(),
                filename=NAME,mime="text/plain",size=len(RAW),sha256=CHECKSUM),"owner")
            self.event=org_store.event(db,self.live.now,"owner","message","Northstar document",
                "The Northstar reference is ready for later work.",peer=actor,notify=True)
            cloud_media.bind(db,[self.key],self.event)
        inbox=agent_messages.poll(self.agent,exchange)["result"]
        self.msg=next(x for x in inbox["messages"] if x["id"]==self.event)
        self.file,=self.msg["files"]
        self.assertEqual(self.file,dict(slot=0,filename=NAME,mime="text/plain",size=len(RAW),sha256=CHECKSUM))
        with self.agent.store() as db:
            offer=agent_mail_context._offer(db,self.agent,self.msg,(),card="",sender=None,
                mail_route=self.live.cfg.live_route)
            names={t["name"] for t in offer.native_contract()}
            self.assertIn("import_shared_file",names)
        # This becomes a prior ordinary source, rather than a current mail turn.
        answer=agent_messages.deliver(self.agent,self.event,"Noted.",exchange,source=self.msg["source"])
        self.assertEqual(answer["result"]["state"],"delivered")
        while agent_messages.catch_up(self.agent,exchange)=="more":pass

    def sdk_current(self):
        client=agent_shared_files.Client(self.agent,self.transport)
        self.assertEqual(client.list(self.event),[self.file])
        self.assertEqual(client.download(self.event,self.file),RAW)
        with self.f.db() as db:
            cloud_media.remove(db,dict(id=self.key,event_id=self.event,confirm=True))
        with self.assertRaises(ValueError):
            client.download(self.event,self.file)

    def visible_without_import(self,context,functions):
        self.assertIn(NAME,str(context))
        self.assertIn(CHECKSUM,str(context))
        self.assertNotIn(RAW.decode(),str(context))
        names={f["name"] for f in functions}
        file=next(f for f in functions if f["name"]=="local_file")
        self.assertIn("search",file["parameters"]["properties"]["action"]["enum"])
        self.assertFalse(names&{"import_shared_file","import_linked_file"})
        self.assertFalse({"import","download"}&set(file["parameters"]["properties"]["action"]["enum"]))
        print("CURRENT_FILE_MENU",sorted(names),file["parameters"]["properties"]["action"]["enum"],flush=True)

    def test_prior_file_work_menu(self):
        from tests.provider_fixtures import reply,response
        goal=self.agent.goal("Review the earlier Northstar document.",text="Use the prior signed reference.")
        with patch("studio.client_provider.HTTPSConnection") as connection:
            client=connection.return_value
            client.getresponse.return_value=reply(response(output=[dict(type="message",role="assistant",
                status="completed",content=[dict(type="output_text",text="I can see the exact reference.")])],
                usage=dict(input_tokens=30,output_tokens=8,cost_micros=7)))
            result=self.agent.run(goal=goal,steps=1)
        self.assertEqual(result["state"],"completed",result)
        self.assertEqual(client.request.call_count,1)
        payload=json.loads(client.request.call_args.kwargs["body"])
        self.visible_without_import(payload["input"],payload["tools"])
        self.sdk_current()

    def call_menu(self,channel):
        call=self.live.open(channel)
        self.live.outside(call.ticket,state="live",seconds=0,channel=channel)
        self.addCleanup(lambda:call.settle({"seconds":1},final=True))
        self.assertTrue(call.current() and call.observer_current())
        context=call.live_context(query="Northstar")
        self.visible_without_import(context,call.file_tools())
        reader=call.native_reader()
        self.assertIsNotNone(reader)
        self.addCleanup(reader.close)
        result=reader.choose("catalog","file-catalog")
        self.assertEqual(result["state"],"read",result)
        reader.finish_delivery("file-catalog",True)
        self.assertNotIn("import_shared_file",str(result))
        self.assertNotIn("import_linked_file",str(result))
        self.assertNotIn(RAW.decode(),str(result))
        print("CURRENT_FILE_CATALOG",channel,[v.get("name") for v in result["choices"]],flush=True)
        self.sdk_current()

    def test_prior_file_private_call_menu(self):self.call_menu("Studio call")
    def test_prior_file_meet_menu(self):self.call_menu("Meet")
