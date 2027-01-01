"""Exact signed group history must not hydrate unrelated active members."""
import json
import os
from unittest import TestCase
from unittest.mock import patch

from studio import org_agent_history as history, org_chat, org_people, org_people_chat, org_store as store
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import measure_reads
from tests.test_agent_chat import Channels


class GroupHistoryScope(TestCase):
    def setUp(self):
        self.q=setup_fixture(self,Channels())
        self.room=self.q.create()
        self.actor=self.q.ids["Bob"]

    def add_person(self,email,name):
        with self.q.team.db() as db:
            revision=db.execute("SELECT revision FROM org_chat_groups WHERE id=%s",(self.room,)).fetchone()[0]
            return org_people.change(db,self.q.team.now,dict(action="add",group_id=self.room,revision=revision,
                        email=email,name=name),owner="owner@example.invalid")["id"]

    def human_post(self,actor,key,body):
        with self.q.team.db() as db:
            revision=db.execute("SELECT revision FROM org_chat_groups WHERE id=%s",(self.room,)).fetchone()[0]
            return org_people_chat.post(db,self.q.team.now,actor,dict(group_id=self.room,revision=revision,
                        body=body,request_id=key))["event_id"]

    def read(self,**kw):
        return self.q.bob.history(group=str(self.room),**kw)

    def add_roster(self,start,end):
        with self.q.team.db() as db:
            db.execute("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,
                    personality,interests,active,created_at)
                SELECT 'history-group-scale-'||i,'coordinator','studio','staff','Unrelated '||i,
                    'Unrelated','Global','','',1,1 FROM generate_series(%s::integer,%s::integer) i""",(start,end))
            db.execute("""INSERT INTO org_arrivals(batch,state,member,reference,invite_hash,expires,identity,public_key)
                SELECT %s,'placed','history-group-scale-'||i,'history-group-scale-'||i,'old',1,
                    'history-group-scale-'||i,'key-'||i FROM generate_series(%s::integer,%s::integer) i""",(self.q.team.batch,start,end))
            db.execute("ANALYZE org_members,org_arrivals")

    def pages(self):
        pages=[]
        before=0
        while True:
            page=self.read(limit=3,before=before)
            pages.append(page)
            if not page["before"]:
                break
            self.assertTrue(not before or page["before"]<before)
            before=page["before"]
            self.assertLess(len(pages),8)
        q=self.q
        return dict(pages=pages,sent=self.read(direction="sent",limit=20),
                    received=self.read(direction="received",limit=20),
                    current=self.read(person=q.ids["Ada"],limit=20),
                    former=self.read(person=q.ids["Cam"],limit=20),
                    human=self.read(person=self.current_human,limit=20))

    def measured(self,label):
        full=[]
        selected=[]
        original=history._names
        def names(*args,**kw):
            result=original(*args,**kw)
            if kw.get("ids") is None:
                full.append(len(result))
            else:
                selected.append(set(result))
            return result
        with patch.object(history,"_names",side_effect=names),measure_reads() as work:
            page=self.pages()
        print("GROUP_HISTORY_SCOPE_MEASURE",json.dumps(dict(label=label,queries=len(work.statements),blocks=work.blocks,
                full_calls=len(full),names=sum(full),selected=[len(n) for n in selected])),flush=True)
        if os.environ["GROUP_HISTORY_LANE"]=="candidate":
            self.assertEqual(full,[])
            permitted={"owner",*self.q.ids.values()}
            self.assertTrue(all(n<=permitted for n in selected),selected)
        return page,work.blocks

    def test_exact_group_history_sparse_dense_and_retained_bylines(self):
        q=self.q
        room=self.room
        # Dan is originally a cross-team colleague. The coordinator moves
        # him to Ada's team through the existing signed placement contract
        # before the genuine room invitation.
        from tests.independent_fixtures import place
        offer=q.lead.work.placements()
        ids={r["name"]:r["application"] for r in offer["packet"]["applications"]}
        q.lead.work.place(offer,dict(partial=True,placements=[place(ids["Dan"],ids["Ada"],"engineering",role="Writer")]),
                          operation="group-history-same-team")
        q.join(room,q.ada,q.lead,"group-history-lead")
        pre=q.ada.chat.post(q.ada.chat.get(room),"Before Bob joined.",operation="group-history-pre")["event_id"]
        q.join(room,q.ada,q.bob,"group-history-bob")
        q.join(room,q.ada,q.cam,"group-history-cam")
        q.join(room,q.ada,q.dan,"group-history-dan")
        self.current_human=self.add_person("current@example.invalid","Current Visitor")
        former_human=self.add_person("former@example.invalid","Former Visitor")
        def post(sender,key,body,**kw):
            return sender.chat.post(sender.chat.get(room),body,operation=key,**kw)["event_id"]
        ada=post(q.ada,"group-history-ada","Current Ada observation.")
        bob=post(q.bob,"group-history-bob-note","Bob acknowledgement.",reply_to=ada)
        cam=post(q.cam,"group-history-cam-note","Former active Cam observation.")
        correction=post(q.cam,"group-history-cam-correction","Former active Cam correction.",supersedes=cam)
        dan=post(q.dan,"group-history-dan-note","Retired Dan observation.")
        lead=post(q.lead,"group-history-lead-note","Current Quinn observation.")
        current=self.human_post(self.current_human,"group-history-current-human","Current visitor observation.")
        former=self.human_post(former_human,"group-history-former-human","Former visitor observation.")
        with q.team.db() as db:
            revision=db.execute("SELECT revision FROM org_chat_groups WHERE id=%s",(room,)).fetchone()[0]
            hidden=org_chat.post(db,q.team.now,dict(group_id=room,revision=revision,
                       body="Child of the hidden branch.",reply_to=pre),answer=True)["event_id"]
        q.cam.chat.leave(q.cam.chat.get(room),operation="group-history-cam-leave")
        with q.team.db() as db:
            store.retire(db,q.team.now,store.member(db,q.ids["Dan"]),"Retired.",False,owner=True)
            revision=db.execute("SELECT revision FROM org_chat_groups WHERE id=%s",(room,)).fetchone()[0]
            org_people.change(db,q.team.now,dict(action="remove",group_id=room,revision=revision,id=former_human),
                              owner="owner@example.invalid")
        sparse,small=self.measured("sparse")
        rows=[item for p in sparse["pages"] for item in p["items"]]
        by_id={r["id"]:r for r in rows}
        ids=[ada,bob,cam,correction,dan,lead,current,former]
        self.assertEqual([r["id"] for r in rows],ids[::-1])
        self.assertFalse({pre,hidden}&by_id.keys())
        self.assertEqual([by_id[i]["name"] for i in ids],["Ada","Bob","Cam","Cam","Dan","Quinn","Current Visitor","Former Visitor"])
        self.assertEqual(by_id[bob]["reply_to"],ada)
        self.assertEqual(by_id[cam]["superseded_by"],correction)
        self.assertEqual(by_id[correction]["supersedes"],cam)
        self.assertEqual([r["id"] for r in sparse["sent"]["items"]],[bob])
        self.assertEqual([r["id"] for r in sparse["received"]["items"]],[i for i in ids[::-1] if i!=bob])
        self.assertEqual([r["id"] for r in sparse["former"]["items"]],[correction,cam])
        self.assertEqual([r["id"] for r in sparse["human"]["items"]],[current])
        self.assertEqual(self.read(person=q.ids["Dan"]),dict(items=[],before=0))
        self.assertEqual(self.read(person=former_human),dict(items=[],before=0))
        self.assertEqual(self.read(person="Cam"),sparse["former"])
        self.assertEqual(self.read(person="Current Visitor"),sparse["human"])
        self.assertEqual([r["id"] for r in self.read(query="Former visitor")["items"]],[former])
        self.assertEqual(self.read(person="Unknown speaker"),dict(items=[],before=0))
        self.add_roster(1,1000)
        medium,mid=self.measured("1000")
        self.assertEqual(medium,sparse)
        self.add_roster(1001,4096)
        dense,large=self.measured("4096")
        self.assertEqual(dense,sparse)
        self.assertEqual(self.read(person="history-group-scale-1"),dict(items=[],before=0))
        self.assertEqual(self.read(person="Cam"),sparse["former"])
        self.assertEqual(self.read(person="Current Visitor"),sparse["human"])
        # Exact active ID wins over another display label, even outside room.
        with q.team.db() as db:
            db.execute("UPDATE org_members SET name=%s WHERE id='history-group-scale-1'",(q.ids["Cam"],))
        self.assertEqual(self.read(person=q.ids["Cam"],limit=20),sparse["former"])
        # Retired literal ID can match an active current name, exactly as the
        # original global resolution does. It still cannot reopen the old author.
        with q.team.db() as db:
            db.execute("UPDATE org_members SET name=%s WHERE id=%s",(q.ids["Dan"],q.ids["Ada"]))
        self.assertEqual([r["id"] for r in self.read(person=q.ids["Dan"])["items"]],[ada])
        print("GROUP_HISTORY_SCOPE_PARITY",json.dumps(dict(ids=ids,blocks=[small,mid,large])),flush=True)

    def test_group_name_fallback_preserves_global_ambiguity_and_exact_current_id(self):
        q=self.q
        q.join(self.room,q.ada,q.bob,"group-name-bob")
        note=q.ada.chat.post(q.ada.chat.get(self.room),"Exact active author.",operation="group-name-note")["event_id"]
        self.assertEqual([r["id"] for r in self.read(person=q.ids["Ada"])["items"]],[note])
        self.assertEqual(self.read(person=q.ids["Cam"]),dict(items=[],before=0))
        self.assertEqual(self.read(person="Ada"),self.read(person=q.ids["Ada"]))
        # Actual allocation reserves unique ordinary name keys; the defensive
        # resolver preserves the old global ambiguity rule if labels collide.
        self.assertIsNone(history._resolve("Shared",{"in":"Shared","out":"shared"}))
        self.assertEqual(history._resolve("in",{"in":"Exact","out":"in"}),"in")
