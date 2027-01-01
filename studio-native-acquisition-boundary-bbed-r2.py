"""Compare signed native discovery with explicit independent SDK acquisition."""
from unittest import TestCase
from unittest.mock import patch

from studio import agent_apps, agent_models, agent_studio_turn, agent_wasm, app_knowledge
from studio import cloud_apps, org_apps
from studio.agent_store import digest
from tests.test_app_skills import SignedSkills, source_tool, skill, WORKED
from tests import peer_reviews


class NativeAcquisitionBoundary(SignedSkills):
    def setUp(self):
        from tests.peer_workspace import PeerWorkspace, _ORIGIN
        # Use the fixture's actual ASGI origin from the original signed join.
        # Do not manufacture or edit a personal placement row after enrollment.
        self.enterContext(patch.object(PeerWorkspace.transport,"studio_origin",_ORIGIN,create=True))
        super().setUp()

    def test_exact_approved_release_is_discovered_but_not_acquired_by_native_menu(self):
        from types import SimpleNamespace
        f=self.f
        f.w.service.apps=f.w.service.swarm.org_apps=org_apps.Hub(native=(app_knowledge.APP,))
        self.enterContext(patch.object(cloud_apps,"time",SimpleNamespace(time=lambda:f.w.now)))
        self.enterContext(patch.object(agent_models,"complete",side_effect=AssertionError("No model inference")))
        self.enterContext(patch.object(agent_wasm,"run",side_effect=AssertionError("Reading is not execution")))
        tool, guidance=source_tool(), skill()
        targets=[]
        for artifact,operation in ((tool,"acquire-boundary-source"),(guidance,"acquire-boundary-skill")):
            item=dict(self.recipe,format="tool",artifact=artifact,title=artifact["name"],body=artifact["purpose"])
            submitted=f.invoke(0,"publish_method",operation,grant=f.grants[0],item=item)["data"]
            self.assertEqual(submitted["state"],"pending")
            targets.append(submitted["id"])
            with f.w.db(write=True) as db:
                peer_reviews.review(db,f.w.now,submitted["id"],WORKED)
        agent=f.w.reopen(1)
        with agent.store() as db:
            placed=agent_studio_turn.scope(db)
        self.assertTrue(placed)
        def wire(packet):
            return f.w.transport(packet)
        wire.studio_origin=placed[0]
        config=dict(studio_scope=placed,studio_actions=["apps"],steps=41)
        reader=agent_studio_turn.NativeReader(agent,wire,config,current=lambda _db:True,
            observer=lambda:True,ticket="approved-acquisition-boundary",snapshot=None)
        self.addCleanup(reader.close)
        def perform(kind,call_id,predicate=lambda _p:True,selection=None):
            key,=[key for key,p in reader._menu().items() if p["studio"]==kind and predicate(p)]
            result=reader.choose(key,call_id,selection)
            self.assertEqual(result["state"],"read",str(result))
            reader.finish_delivery(call_id,True)
            return result["observations"][-1]["result"]
        with patch.object(agent_studio_turn,"transport",return_value=wire):
            perform("catalog","catalog")
            metadata=perform("tools","tools",lambda p:p["app"]["id"]==app_knowledge.APP.id)
            listings=list(metadata["items"])
            while metadata.get("next"):
                cursor=metadata["next"]
                metadata=perform("tools",f"tools-{cursor}",lambda p:p.get("cursor")==cursor)
                listings.extend(metadata["items"])
            acquired,=[t for t in listings if t["name"]=="acquire_tool"]
            self.assertEqual(acquired["effect"],"read")
            self.assertEqual(acquired["protocol"],dict(channel="board",command="fetch",operation=True))
            self.assertFalse(any(p.get("tool",{}).get("name")=="acquire_tool"
                                 for p in reader._menu().values()))
            perform("describe","search-description",lambda p:p["tool"]["name"]=="search")
            # The exact signed search descriptor supports a chosen public key.
            # Each isolated native menu admits one search contract, so use the
            # first approved source tool here and test the skill via the SDK below.
            metadata=perform("call","search-source",lambda p:p["tool"]["name"]=="search",
                             selection={"query":f"tool:{targets[0]}"})
            row,=metadata["data"]["tools"]
            self.assertEqual(row["release"],f"peer:{targets[0]}:1")
            self.assertNotIn(tool["source"],str(row))
            self.assertFalse(any(p.get("tool",{}).get("name")=="acquire_tool"
                                 for p in reader._menu().values()))
            with f.w.db() as db:
                before=db.execute("SELECT count(*) FROM org_peer_use WHERE resource='tools'").fetchone()[0]
            app=next(r["plan"]["app"] for r in reader.records if r["kind"]=="tools")
            guessed=dict(studio="describe",app=app,tool=acquired)
            self.assertEqual(reader.choose(digest(guessed),"unoffered-acquire"),dict(state="unavailable"))
            with f.w.db() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM org_peer_use WHERE resource='tools'").fetchone()[0],before)
        # The identical enrolled actor, original current board grant, exact
        # releases and signed in-process transport can acquire without running.
        for target,artifact in zip(targets,(tool,guidance)):
            release=f"peer:{target}:1"
            result=f.b.fetch(release,grant=f.grants[1],purpose="Inspect the approved release locally.")
            self.assertEqual(result["artifact"],artifact)
            self.assertEqual(result["record"]["release"],release)
        with f.w.db() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM org_peer_use WHERE resource='tools'").fetchone()[0],before+2)
        print("NATIVE_ACQUISITION_BOUNDARY",dict(descriptor=True,metadata=True,offered=False,
                 unauthorized_guess=False,sdk_exact=2,acquisition_audit_delta=2),flush=True)
