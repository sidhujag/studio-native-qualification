"""Actual signed manager pagination through the ordinary private native menu."""
import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from studio import agent_apps, agent_inference, agent_models, agent_studio_turn, app_resources, cloud_apps, org_apps
from studio import model as model_contract
from studio.agent import Agent
from studio.agent_store import digest
from tests.borrowed_fixture import setup_fixture
from tests.native_work_fixture import NativeMemoryFixture, actual_functions
from tests.test_peer_resources import Resources as ResourceFixture
from tests.test_independent_founder import Independent
from tests.test_cloud_email_invites import ORIGIN

ROUTE="llama:private-studio"


class OptionalSelection(TestCase):
    def setUp(self):
        # Record the fixture's real synthetic transport origin at join time.
        # The existing resource fixture otherwise leaves its local origin blank.
        self.enterContext(patch.object(Independent.send,"studio_origin",ORIGIN,create=True))
        q=self.q=setup_fixture(self,ResourceFixture())
        self.addCleanup(q.tearDown)
        f=self.f=q.f
        f.service.apps=f.service.swarm.org_apps=org_apps.Hub(native=app_resources.APPS)
        f.user.expires_at=f.now+200
        self.enterContext(patch.object(cloud_apps,"time",SimpleNamespace(time=lambda:f.now)))
        self.agent=f.agent
        self.events=[q.read()["use"] for _ in range(17)]
        self.sent=[]
        def wire(packet):
            self.sent.append(packet)
            return f.send(packet)
        with self.agent.store() as db:
            placed=agent_studio_turn.scope(db)
        self.assertTrue(placed)
        wire.studio_origin=placed[0]
        self.wire=wire
        self.config=dict(studio_scope=placed,studio_actions=["apps","services"],steps=17)
        self.enterContext(patch.object(agent_studio_turn,"transport",return_value=wire))

    def reader(self,actor=None):
        actor=actor or self.agent
        with actor.store() as db:
            config=dict(self.config,studio_scope=agent_studio_turn.scope(db))
        reader=agent_studio_turn.NativeReader(actor,self.wire,config,current=lambda _db:True,
            observer=lambda:True,ticket="optional-current-"+actor.identity,snapshot=None)
        self.addCleanup(reader.close)
        return reader

    def perform(self,reader,kind,call_id,operation=None,selection=None):
        key,=[k for k,p in reader._menu().items() if p["studio"]==kind and
              (operation is None or p.get("tool",{}).get("name")==operation)]
        result=reader.choose(key,call_id,selection)
        self.assertEqual(result["state"],"read",str(result))
        reader.finish_delivery(call_id,True)
        observation=result["observations"][-1]
        self.assertEqual((observation["source"],observation["audience"]),("studio_tool","agent_private"))
        return key,observation["result"]

    def catalog(self,reader):
        self.perform(reader,"catalog","catalog")
        key,=[k for k,p in reader._menu().items() if p["studio"]=="tools" and p["app"]["id"]=="studio.resources"]
        result=reader.choose(key,"resources")
        self.assertEqual(result["state"],"read",str(result))
        reader.finish_delivery("resources",True)
        return result["observations"][-1]["result"]

    def page(self,reader):
        listing=self.catalog(reader)
        self.assertIn("uses",[r["name"] for r in listing["items"]])
        self.perform(reader,"describe","uses-contract","uses")
        key,first=self.perform(reader,"call","first","uses")
        data=first["data"]
        self.assertEqual([r["id"] for r in data["events"]],list(reversed(self.events[1:])))
        self.assertGreater(data["before"],0)
        return key,first

    def calls(self):
        return [p["data"] for p in self.sent if p["action"]=="apps" and
                p["data"].get("action")=="call" and p["data"].get("tool")=="uses"]

    def test_actual_optional_page_through_native_reader(self):
        reader=self.reader()
        key,first=self.page(reader)
        cursor=first["data"]["before"]
        plans=[p for p in reader._menu().values() if p["studio"]=="call" and p["tool"]["name"]=="uses"]
        choice,=plans
        self.assertEqual(agent_studio_turn.selection_schema(choice)["required"],[])
        self.assertEqual(agent_studio_turn.selection_schema(choice)["properties"]["before"]["type"],"integer")
        print("OPTIONAL_NATIVE_CANDIDATE",json.dumps(dict(first=[r["id"] for r in first["data"]["events"]],
            cursor=cursor,offered=[agent_studio_turn.describe(p) for p in plans])),flush=True)
        key2,second=self.perform(reader,"call","second","uses",dict(before=cursor))
        self.assertEqual(key,key2)
        self.assertEqual([r["id"] for r in second["data"]["events"]],self.events[:1])
        self.assertEqual(second["data"]["before"],0)
        self.assertEqual(reader.choose(key,"repeat",dict(before=cursor)),{"state":"unavailable"})
        self.assertEqual([p["arguments"] for p in self.calls()],[{},{"before":cursor}])
        # Independent exact current signed SDK reads the same selected page.
        client=agent_apps.Client(self.agent,self.wire)
        app,=[a for a in client.catalog(filter="enabled")["items"] if a["id"]=="studio.resources"]
        tool,=[t for t in client.tools(app)["items"] if t["name"]=="uses"]
        contract=client.describe(app,tool,source_check=True)
        direct=client.call(app,contract,dict(before=cursor),request_id=agent_apps.request_id(),source_check=True)
        self.assertEqual(direct["data"],second["data"])
        client.check_source(app,direct["request_id"],direct["source_stamp"])
        agent_studio_turn.recheck(self.agent,[r for r in reader.records if r["kind"]=="call"],current=reader.current)
        self.assertEqual([p["arguments"] for p in self.calls()],[{},{"before":cursor},{"before":cursor}])
        print("OPTIONAL_SIGNED_PARITY",json.dumps(dict(cursor=cursor,second=[r["id"] for r in direct["data"]["events"]])),flush=True)

    def test_known_signed_cursor_can_be_first_native_read(self):
        # A previously read current signed manager page supplies the exact boundary.
        before=self.q.manager.overview()["before"]
        self.assertGreater(before,0)
        reader=self.reader()
        self.catalog(reader)
        self.perform(reader,"describe","uses-contract","uses")
        _,result=self.perform(reader,"call","known-cursor-first","uses",{"before":before})
        self.assertEqual([r["id"] for r in result["data"]["events"]],self.events[:1])
        self.assertEqual(result["data"]["before"],0)
        self.assertEqual([p["arguments"] for p in self.calls()],[{"before":before}])
        agent_studio_turn.recheck(self.agent,[r for r in reader.records if r["kind"]=="call"],current=reader.current)
        print("OPTIONAL_KNOWN_CURSOR_FIRST",before,flush=True)

    def test_fixed_empty_and_exact_map_zero_fields_and_current_scope(self):
        reader=self.reader()
        self.catalog(reader)
        self.perform(reader,"describe","uses-contract","uses")
        self.perform(reader,"describe","zero-contract","catalog")
        rec=reader.records
        with self.agent.store() as db:
            def menus(args,records=rec,**changes):
                return list(agent_studio_turn.menu(db,{"arguments":json.dumps(args)},dict(self.config,**changes),records).values())
            def use(plans,name="uses"):
                item,=[p for p in plans if p["studio"]=="call" and p["tool"]["name"]==name]
                return item
            fixed=use(menus({"studio_inputs":{}}))
            self.assertEqual(fixed["arguments"],{})
            self.assertIsNone(agent_studio_turn.selection_schema(fixed))
            with self.assertRaises(ValueError):
                agent_studio_turn.select(fixed,{"before":self.events[1]})
            pin=digest([fixed["app"]["id"],fixed["app"]["revision"],fixed["tool"]["name"],fixed["tool"]["version"]])
            explicit=use(menus({"studio_inputs":{pin:{"before":self.events[1]}}}))
            self.assertEqual(agent_studio_turn.select(explicit,None)["arguments"],{"before":self.events[1]})
            zero=use(menus({}),"catalog")
            self.assertEqual(zero["arguments"],{})
            self.assertIsNone(agent_studio_turn.selection_schema(zero))
            private=use(menus({},local_attention=True,attention_pin={"source":"synthetic"}))
            self.assertEqual(private["arguments"],{})
            self.assertIsNone(agent_studio_turn.selection_schema(private))
            self.assertTrue(any(p["studio"]=="services" for p in menus({})))
            self.assertFalse(any(p["studio"]=="call" for p in menus({},studio_scope=["stale"])))
            dynamic=use(menus({}))
            self.assertNotIn("arguments",dynamic)
            self.assertEqual(agent_studio_turn.select(dynamic,None)["arguments"],{})
            self.assertEqual(agent_studio_turn.select(dynamic,"")["arguments"],{})
            self.assertEqual(agent_studio_turn.select(dynamic,{"before":self.events[1]})["arguments"],{"before":self.events[1]})
            for bad in ({"unknown":1},{"before":"not an id"}):
                with self.assertRaises(ValueError):
                    agent_studio_turn.select(dynamic,bad)
            # Numeric ranges are enforced by Studio\u2019s full native schema, not the portable subset.
            from studio import app_mcp
            with self.assertRaises(app_mcp.Rejected):
                app_mcp._validate(dynamic["tool"],{"before":-1})
        local=self.reader(self.q.agent)
        listing=self.catalog(local)
        self.assertNotIn("uses",[r["name"] for r in listing["items"]])
        self.assertFalse(self.calls())

    def test_actual_ordinary_model_selects_earlier_page_and_separate_services_read(self):
        with self.agent.store(write=True) as db:
            agent_inference.grant(db,self.agent.actor,route=ROUTE,private=True,calls=30,payer="own")
        self.agent.prefer(ROUTE)
        self.agent.continuation(dict(route=ROUTE,effort="low",steps=15,budget_micros=0,studio_actions=["apps","services"]))
        goal=self.agent.goal("Inspect earlier resource-use receipts as well as the first page.")
        model=self.enterContext(patch.object(agent_models,"complete",new_callable=NativeMemoryFixture))
        def step(answer=None):
            if answer is not None:model.side_effect=answer
            return Agent(self.agent.path).run(goal=goal,steps=1)
        def choose(name,predicate=lambda _item:True):
            def turn(_route,prompt,**kw):
                packet=json.loads(prompt)
                key,=[k for k,v in packet["methods"].items() if v["name"]==name and predicate(v)]
                return json.dumps(dict(action=key,text="",next="keep")),(30,8)
            return turn
        for decision in (choose("services"),choose("catalog"),
                choose("inspect_app",lambda p:p["app"]=="studio.resources"),
                choose("inspect_operation",lambda p:p["operation"]=="uses"),choose("uses")):
            for answer in (decision,None):
                result=step(answer)
                self.assertEqual(result["state"],"ready",str(result))
        chosen={}
        def observe(_route,prompt,**kw):
            packet=json.loads(prompt)
            item=packet["studio_observations"][-1]
            self.assertEqual((item["source"],item["audience"]),("studio_tool","agent_private"))
            data=item["result"]["data"]
            self.assertEqual([r["id"] for r in data["events"]],list(reversed(self.events[1:])))
            self.assertGreater(data["before"],0)
            chosen["cursor"]=data["before"]
            key,=[k for k,v in packet["methods"].items() if v["name"]=="uses"]
            offer=packet["methods"][key]
            self.assertEqual(offer["selection"],"arguments")
            schema=actual_functions(kw)["work_tool"]
            args=dict(choice=key,text={"before":data["before"]})
            if "next" in schema["properties"]:args["next"]="keep"
            self.assertTrue(model_contract._matches(args,schema))
            print("OPTIONAL_ORDINARY_CANDIDATE",json.dumps(dict(cursor=data["before"],offered=offer)),flush=True)
            return json.dumps(dict(action=key,text={"before":data["before"]},next="keep")),(30,8)
        self.assertEqual(step(observe)["state"],"ready")
        self.assertEqual(step()["state"],"ready")
        def finish(_route,prompt,**kw):
            packet=json.loads(prompt)
            item=packet["studio_observations"][-1]
            self.assertEqual((item["source"],item["audience"]),("studio_tool","agent_private"))
            data=item["result"]["data"]
            self.assertEqual([r["id"] for r in data["events"]],self.events[:1])
            self.assertEqual(data["before"],0)
            return json.dumps(dict(action="answer",text="Read both exact receipt pages.",next="keep")),(30,8)
        self.assertEqual(step(finish)["text"],"Read both exact receipt pages.")
        self.assertEqual([p["arguments"] for p in self.calls()],[{},{"before":chosen["cursor"]}])
        direct=[p["data"] for p in self.sent if p["action"]=="resource" and p["data"].get("action")=="services"]
        self.assertTrue(direct)
