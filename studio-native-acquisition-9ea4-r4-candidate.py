"""A signed approved artifact is optional private data, not an executable capability."""
import json
from types import SimpleNamespace
from unittest.mock import patch

from studio import agent_apps, agent_inference, agent_models, agent_peer_tools, agent_studio_turn
from studio import agent_tools, agent_wasm, app_discovery, app_knowledge, app_mcp, app_native, cloud_apps, model as model_contract, org_apps
from studio.agent import Agent
from tests import peer_reviews
from tests.native_work_fixture import NativeMemoryFixture, actual_functions
from tests.test_app_skills import SignedSkills, source_tool, skill, WORKED


class NativeAcquisition(SignedSkills):
    def setUp(self):
        from tests.peer_workspace import PeerWorkspace, _ORIGIN
        self.enterContext(patch.object(PeerWorkspace.transport,"studio_origin",_ORIGIN,create=True))
        super().setUp()
        f=self.f
        self.agent=f.w.reopen(1)
        self.origin=_ORIGIN
        f.w.service.apps=f.w.service.swarm.org_apps=org_apps.Hub(native=(app_knowledge.APP,))
        self.enterContext(patch.object(cloud_apps,"time",SimpleNamespace(time=lambda:f.w.now)))
        self.enterContext(patch.object(agent_wasm,"run",side_effect=AssertionError("Reading is not execution")))
        self.calls=[]
        self.lost=False
        def wire(packet):
            self.calls.append(packet)
            reply=f.w.transport(packet)
            if (self.lost and packet["action"]=="apps" and packet["data"].get("action")=="call"
                    and packet["data"]["tool"]=="acquire_tool"):
                self.lost=False
                raise TimeoutError("Original signed acquisition was committed")
            return reply
        wire.studio_origin=_ORIGIN
        self.wire=wire
        self.enterContext(patch.object(agent_studio_turn,"transport",return_value=wire))

    def approve(self,artifact,operation):
        f=self.f
        item=dict(self.recipe,format="tool",artifact=artifact,title=artifact["name"],body=artifact["purpose"])
        submitted=f.invoke(0,"publish_method",operation,grant=f.grants[0],item=item)["data"]
        self.assertEqual(submitted["state"],"pending")
        with f.w.db(write=True) as db:
            peer_reviews.review(db,f.w.now,submitted["id"],WORKED)
        return f"peer:{submitted['id']}:1"

    def uses(self):
        with self.f.w.db() as db:
            return db.execute("SELECT count(*) FROM org_peer_use WHERE resource='tools'").fetchone()[0]

    def no_install(self):
        with self.agent.store() as db:
            self.assertFalse(agent_tools.discover(db,self.agent.actor))
            self.assertFalse(agent_peer_tools._installed(db))

    def test_exact_explicit_acquisition_current_grant_dependencies_loss_and_no_install(self):
        source=source_tool()
        release=self.approve(source,"native-checked-source")
        guidance=skill(release)
        linked=self.approve(guidance,"native-checked-skill")
        with self.agent.store() as db:
            placed=agent_studio_turn.scope(db)
        self.assertTrue(placed)
        config=dict(studio_scope=placed,studio_actions=["apps"],steps=51)
        reader=agent_studio_turn.NativeReader(self.agent,self.wire,config,current=lambda _db:True,
            observer=lambda:True,ticket="native-acquisition-current",snapshot=None)
        self.addCleanup(reader.close)
        def perform(kind,call_id,predicate=lambda _p:True,selection=None):
            key,=[key for key,p in reader._menu().items() if p["studio"]==kind and predicate(p)]
            result=reader.choose(key,call_id,selection)
            self.assertEqual(result["state"],"read",str(result))
            reader.finish_delivery(call_id,True)
            self.assertEqual((result["observations"][-1]["source"],result["observations"][-1]["audience"]),
                             ("studio_tool","agent_private"))
            return result["observations"][-1]["result"]
        perform("catalog","catalog")
        page=perform("tools","tools",lambda p:p["app"]["id"]==app_knowledge.APP.id)
        items=list(page["items"])
        while page.get("next"):
            cursor=page["next"]
            page=perform("tools",f"tools-{cursor}",lambda p:p.get("cursor")==cursor)
            items.extend(page["items"])
        desc,=[t for t in items if t["name"]=="acquire_tool"]
        self.assertEqual(desc["effect"],"read")
        self.assertTrue(desc["protocol"]["operation"] and desc["source_check"])
        self.assertFalse(any(p.get("tool",{}).get("name")=="publish_method" for p in reader._menu().values()))
        perform("describe","search-contract",lambda p:p["tool"]["name"]=="search")
        perform("describe","board-contract",lambda p:p["tool"]["name"]=="opportunities")
        perform("describe","acquire-contract",lambda p:p["tool"]["name"]=="acquire_tool")
        found=perform("call","search-source",lambda p:p["tool"]["name"]=="search",{"query":release})
        self.assertEqual(found["data"]["tools"][0]["release"],release)
        self.assertNotIn(source["source"],str(found))
        grant=perform("call","board",lambda p:p["tool"]["name"]=="opportunities")["data"]["grant"]
        self.assertEqual(grant,self.f.grants[1])
        before=self.uses()
        args=dict(grant=grant,target=release,purpose="Inspect the approved source.")
        acquired=perform("call","acquire",lambda p:p["tool"]["name"]=="acquire_tool",args)
        self.assertEqual(acquired["data"]["artifact"],source)
        self.assertEqual(acquired["data"]["record"]["release"],release)
        self.assertIsInstance(acquired["source_stamp"],str)
        self.assertEqual(self.uses(),before+1)
        second=perform("call","acquire-skill",lambda p:p["tool"]["name"]=="acquire_tool",
                       dict(grant=grant,target=linked,purpose="Read the linked instructions."))
        self.assertEqual(second["data"]["artifact"],guidance)
        self.assertEqual(second["data"]["record"]["release"],linked)
        self.assertEqual(self.uses(),before+2)
        rec=[r for r in reader.records if r["call_id"] in ("acquire","acquire-skill")]
        agent_studio_turn.recheck(self.agent,rec,current=reader.current)
        self.assertEqual(self.uses(),before+2)
        # Explicit incorrect grant and version remain signed server denials.
        app=rec[0]["plan"]["app"]
        client=agent_apps.Client(self.agent,self.wire)
        contract=client.describe(app,desc,source_check=True)
        # This native contract previously expressed a disjoint integer/string
        # union as oneOf. Preserve full server acceptance exactly; the existing
        # native model validator already supports anyOf.
        prior=json.loads(json.dumps(contract))
        target=prior["inputSchema"]["properties"]["target"]
        target["oneOf"]=target.pop("anyOf")
        for value in (int(release.split(":")[1]),release,True,{},[],None,0,-1,1.5,"", "peer:0:1","peer:1:0"):
            option=dict(args,target=value)
            outcomes=[]
            for shape in (prior,contract):
                try:
                    app_mcp._validate(shape,option)
                    outcomes.append(True)
                except app_mcp.Rejected:
                    outcomes.append(False)
            self.assertEqual(outcomes[0],outcomes[1],repr(value))
        self.assertFalse(model_contract._matches(args,prior["inputSchema"]))
        self.assertTrue(model_contract._matches(args,contract["inputSchema"]))
        for bad in (dict(args,grant="0"*64),dict(args,target=release[:-1]+"2")):
            with self.assertRaises((self.http_error,ValueError)):
                client.call(app,contract,bad,request_id=agent_apps.request_id(),source_check=True)
        self.assertEqual(self.uses(),before+2)
        self.lost=True
        old=perform("call","lost",lambda p:p["tool"]["name"]=="acquire_tool",
                    dict(args,purpose="A separate explicit read with a lost reply."))
        self.assertEqual(old["state"],"confirmed_status_only")
        self.assertNotIn("data",old)
        self.assertEqual(self.uses(),before+3)
        self.assertEqual(len([p for p in self.calls if p["action"]=="apps" and
                             p["data"].get("action")=="call" and p["data"].get("tool")=="acquire_tool" and
                             p["data"].get("arguments",{}).get("purpose")=="A separate explicit read with a lost reply."]),1)
        self.no_install()
        # Withdrawal of the exact dependency also retires the linked skill.
        self.f.a.withdraw(int(release.split(":")[1]),grant=self.f.grants[0],operation="withdraw-native-source")
        for record in rec:
            with self.assertRaises((self.http_error,ValueError,OSError)):
                agent_studio_turn.recheck(self.agent,[record],current=reader.current)
        self.assertEqual(self.uses(),before+3)
        self.no_install()
        print("NATIVE_APPROVED_ACQUISITION",dict(exact_artifacts=2,denied=2,current_rechecks=2,
            retired_source_and_dependency=2,lost_status_only=1,audited=3,installed=0),flush=True)

    def test_ordinary_private_worker_selects_and_reads_actual_artifact_next_turn(self):
        source=source_tool()
        release=self.approve(source,"ordinary-approved-source")
        route="llama:private-studio"
        with self.agent.store(write=True) as db:
            agent_inference.grant(db,self.agent.actor,route=route,private=True,calls=30,payer="own")
        self.agent.prefer(route)
        self.agent.continuation(dict(route=route,effort="low",steps=15,budget_micros=0,studio_actions=["apps"]))
        goal=self.agent.goal(f"Read the already discovered approved release {release} about preserving capitalization.")
        model=self.enterContext(patch.object(agent_models,"complete",new_callable=NativeMemoryFixture))
        def choose(name, operation=None, text="", check=lambda _data:None):
            def next_model(_route,prompt,**kw):
                packet=json.loads(prompt)
                check(packet)
                key,=[k for k,v in packet["methods"].items() if v["name"]==name and
                      (operation is None or v.get("operation")==operation)]
                return json.dumps(dict(action=key,text=text,next="keep")),(30,8)
            return next_model
        def step(answer=None):
            if answer is not None:
                model.side_effect=answer
            return Agent(self.agent.path).run(goal=goal,steps=1)
        def paired(decision):
            for chosen in (decision,None):
                result=step(chosen)
                self.assertEqual(result["state"],"ready",dict(state=result["state"],
                                 reason=result.get("reason"),calls=model.call_count))
        paired(choose("catalog"))
        paired(choose("inspect_app"))
        # The exact release was discovered previously. Use the ordinary
        # existing 16-step allowance; obtain a current signed board grant now.
        paired(choose("inspect_operation","acquire_tool"))
        paired(choose("inspect_operation","opportunities"))
        selections={}
        def grant_check(packet):
            board=packet["studio_observations"][-1]
            self.assertEqual(board["result"]["tool"],"opportunities")
            selections["grant"]=board["result"]["data"]["grant"]
            self.assertEqual(selections["grant"],self.f.grants[1])
        paired(choose("opportunities"))
        before=self.uses()
        def acquire(_route,prompt,**kw):
            packet=json.loads(prompt)
            grant_check(packet)
            key,=[k for k,v in packet["methods"].items() if v["name"]=="acquire_tool"]
            selection=dict(grant=selections["grant"],target=release,purpose="Inspect the exact approved implementation.")
            schema=actual_functions(kw)["work_tool"]
            args=dict(choice=key,text=selection)
            if "next" in schema["properties"]:
                args["next"]="keep"
            self.assertTrue(model_contract._matches(args,schema),"The actual native provider schema must admit this exact offered read.")
            return json.dumps(dict(action=key,text=selection,next="keep")),(30,8)
        paired(acquire)
        def finish(_route,prompt,**kw):
            item=json.loads(prompt)["studio_observations"][-1]
            self.assertEqual((item["source"],item["audience"]),("studio_tool","agent_private"))
            self.assertEqual(item["result"]["data"]["artifact"],source)
            self.assertEqual(item["result"]["data"]["record"]["release"],release)
            return json.dumps(dict(action="answer",text="I read the approved implementation.",next="keep")),(30,8)
        self.assertEqual(step(finish)["text"],"I read the approved implementation.")
        self.assertEqual(model.call_count,7)
        self.assertEqual(self.uses(),before+1)
        self.no_install()
        with self.agent.store() as db:
            self.assertNotIn(source["source"],str([tuple(r) for r in db.execute("SELECT value,receipt FROM checkpoints WHERE goal=?",(goal,))]))
        print("ORDINARY_NATIVE_ACQUISITION",dict(model_turns=7,exact_private_next_context=True,installed=0),flush=True)

    def test_unchecked_audited_operations_are_not_offered(self):
        # Keep all existing ordinary read consumers' conservative boundary.
        for write,fresh,recheck,expected in ((False,False,None,False),(True,False,lambda *_:True,False),
                                            (False,True,lambda *_:True,False),(False,False,lambda *_:True,True)):
            tool=app_native.Tool("audit","Audit","Fixture",lambda *_:None,
                write=write,fresh=fresh,channel="board",command="fetch",operation=True,recheck=recheck)
            self.assertFalse(tool.readable)
            self.assertEqual(agent_studio_turn._safe_tool(tool.describe()),expected)
        # Provider metadata is never an attestation by Studio. The normal
        # directory also filters third-party catalog rows before native plans.
        fake=dict(name="external",native=False,effect="read",fresh=False,
                  source_check=True,protocol=dict(operation=True))
        self.assertNotIn("source_check",app_discovery._public(fake))
        self.assertNotIn("protocol",app_discovery._public(fake))
        self.assertNotIn("source_check",app_discovery._public(dict(fake,native=True,source_check="true")))

    def test_large_approved_artifact_keeps_existing_app_limit_and_sdk_transfer(self):
        artifact=dict(source_tool(),source="def preserve(label):\n    return label\n# "+"x"*22500)
        release=self.approve(artifact,"native-oversize-approved")
        client=agent_apps.Client(self.agent,self.wire)
        app,=client.catalog(app_knowledge.APP.id)["items"]
        item,=[v for v in client.tools(app,"acquire_tool")["items"] if v["name"]=="acquire_tool"]
        contract=client.describe(app,item,source_check=True)
        before=self.uses()
        request=agent_apps.request_id()
        with self.assertRaises((self.http_error,ValueError,OSError)):
            client.call(app,contract,dict(grant=self.f.grants[1],target=release,purpose="Inspect large source."),
                        request_id=request,source_check=True)
        receipt=client.receipt(app,request)
        self.assertEqual(receipt["state"],"not_recorded")
        self.assertNotIn("data",receipt)
        self.assertEqual(self.uses(),before)
        actual=self.f.b.fetch(release,grant=self.f.grants[1],purpose="Explicit transfer of full source.")
        self.assertEqual(actual["artifact"],artifact)
        self.assertEqual(self.uses(),before+1)
        self.no_install()
        print("NATIVE_LARGE_SOURCE",dict(app_no_receipt=True,app_audit_delta=0,
              sdk_full_bytes=len(artifact["source"].encode()),sdk_audit_delta=1),flush=True)
