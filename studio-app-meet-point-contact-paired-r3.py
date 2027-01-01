"""Actual signed own Meet visit contact check, no provider/remote calendar."""
import json
import os
import traceback
from unittest.mock import patch
from uuid import uuid4

from studio import agent_arrival, cloud_calendar, org_voice_access, org_attendance, org_app_results
from studio.agent import Agent
from tests.native_pg_metrics import measure_reads
from tests.test_app_meet_worker import Invitations, admit, connect
from tests.test_calendar_tags import ACTOR, event
from tests.test_agent_arrival import PROFILE
from tests.independent_fixtures import place
from tests.meet_fixtures import verified_guest


LANE=os.environ["VISIT_CONTACT_LANE"]
assert LANE in ("parent","candidate")


class VisitContact(Invitations):
    def add_tag(self,index):
        t=self.t
        code=t.api(dict(action="invite",batch=t.api()["batch"]))["invitation"]
        member=Agent.create(t.root/("visit-contact-"+str(index)),"Tala Staff "+str(index))
        joined=agent_arrival.join(member,code,dict(PROFILE,name=member.name),t.send)
        self.assertEqual(joined["state"],"submitted")
        preview=agent_arrival.call(t.agent,"placement",dict(action="preview"),t.send)["result"]
        row,=[p for p in preview["packet"]["applications"] if not p["current"]]
        manager="founder"
        if index>16:
            parent,=[p for p in preview["packet"]["applications"]
                     if p["current"] and p["name"]=="Tala Staff 1"]
            manager=parent["application"]
        choice=place(row["application"],manager=manager,rank="manager" if index==1 else "staff")
        def send(packet):
            response=t.agent_http.post("/api/studio?op=arrival",json=packet)
            self.assertEqual(response.status_code,200,(index,response.text))
            return response.json()
        result=agent_arrival.call(t.agent,"placement",dict(action="apply",operation="visit-contact-"+str(index),
            grant=preview["grant"],stamp=preview["stamp"],plan=dict(partial=True,placements=[choice])),send)["result"]
        self.assertEqual(result.get("placed"),1,(index,result))
        actor=agent_arrival.call(member,"status",{},t.send)["member"]
        self.assertTrue(self.f.consent(agent=member)["enabled"])
        return member,actor

    def sample(self,tool,size,address):
        t=self.t
        with t.db() as db:
            broad=cloud_calendar.contacts(db,config=t.service.config)
            self.assertEqual(len(broad),size)
            self.assertEqual(broad[ACTOR],address)
        original=cloud_calendar.contacts
        rows=[]
        def contacts(db,**kw):
            with patch.object(org_voice_access,"_grant",wraps=org_voice_access._grant) as grants,measure_reads() as work:
                result=original(db,**kw)
            calls=[c.args[1] for c in grants.call_args_list]
            self.assertEqual(result.get(ACTOR),address)
            self.assertEqual(set(calls),{ACTOR} if LANE=="candidate" else set(broad))
            self.assertEqual(len(calls),1 if LANE=="candidate" else size)
            rows.append(dict(seats=size,grant_checks=len(calls),queries=len(work.statements),blocks=work.blocks))
            return result
        with patch.object(cloud_calendar,"contacts",side_effect=contacts):
            result=self.client.call(self.app,tool,{},request_id=uuid4().hex,source_check=True)
        self.assertEqual(len(rows),1)
        print("VISIT_CONTACT_SCOPE",json.dumps(rows[0]),flush=True)
        self.assertTrue(self.client.check_source(self.app,result["request_id"],result["source_stamp"]))
        with t.db() as db:
            self.assertEqual(cloud_calendar.contacts(db,config=t.service.config),broad)
        return result

    def test_signed_connected_own_visit_contact_projection_and_retirement(self):
        t=self.t
        t.api(dict(action="access",goal="Review a draft",enabled=True,preview=t.api()["access"]["preview"]))
        item=event(self.tag)
        self.f.publish([item])
        invitation=self.f.accept_watch(item)[ACTOR]
        admit(t.service,invitation)
        tool=self.client.describe(self.app,self.listed()["my_visit"],source_check=True)
        self.assertTrue(tool["source_check"])
        # Expose a fixture exception before the HTTP handler converts it to
        # its deliberately generic 503. Keep all original signed assertions.
        original_local=org_app_results._local
        def traced(*args,**kwargs):
            try:
                return original_local(*args,**kwargs)
            except Exception:
                traceback.print_exc()
                raise
        self.enterContext(patch.object(org_app_results,"_local",traced))
        ordinary=self.call("my_visit")["meet"]
        self.assertEqual(ordinary["state"],"connected")
        first=self.sample(tool,1,invitation.address)
        self.assertEqual(first["data"]["meet"],ordinary)
        current=first["data"]["meet"]
        self.assertEqual(current["state"],"connected")
        self.assertEqual(set(current["actions"]),{"leave","rejoin"})
        other=None
        for i in range(1,32):
            member,actor=self.add_tag(i)
            if i==2:
                other=member,actor
            if i in (9,31):
                with t.db(True) as db:
                    db.execute("ANALYZE org_members,org_arrivals,org_voice_grants")
                result=self.sample(tool,i+1,invitation.address)
                self.assertEqual(result["data"],first["data"])
                self.assertEqual(result["actions"],first["actions"])
                self.assertEqual(result["summary"],first["summary"])
        member,actor=other
        peer=connect(t,t.send,member)
        app,=peer.catalog()["items"]
        own={v["name"]:v for v in peer.tools(app)["items"]}
        self.assertIsNone(peer.call(app,own["my_visit"],{},request_id=uuid4().hex)["data"]["meet"])
        with self.assertRaises(ValueError):
            peer.call(app,tool,{},request_id=uuid4().hex)
        self.assertTrue(self.client.check_source(self.app,first["request_id"],first["source_stamp"]))
        # A verified replacement contact no longer matches the original
        # call's exact ticket/address proof; allow only its original leave.
        with t.db(True) as db:
            verified_guest(db,t.service,ACTOR,"new@example.invalid")
            self.assertEqual(org_attendance.view(db,ACTOR,t.now)["reference"],current["reference"])
        unconfirmed=self.call("my_visit")["meet"]
        self.assertEqual(unconfirmed["reference"],current["reference"])
        self.assertEqual(unconfirmed["state"],"connection unconfirmed")
        self.assertEqual(unconfirmed["actions"],["leave"])
        with self.assertRaises(ValueError):
            self.client.check_source(self.app,first["request_id"],first["source_stamp"])
        self.f.consent(False)
        self.assertNotIn("my_visit",self.listed())
        self.f.api.assert_not_called()
        t.smtp.assert_not_called()
