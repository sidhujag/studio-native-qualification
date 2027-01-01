"""Actual signed one-conversation history pages independent of unrelated roster size."""
from contextlib import nullcontext
import json
import os
from unittest import TestCase
from unittest.mock import patch

from studio import org_agent_history as history, org_chat, org_store as store
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import measure_reads
from tests.test_agent_chat import Channels


class PairHistoryScope(TestCase):
    def setUp(self):
        self.q=setup_fixture(self,Channels())
        self.actor=self.q.ids["Bob"]
        self.peer=self.q.ids["Ada"]

    def post_pair(self):
        q=self.q
        originals=[]
        others=[]
        def acknowledge(recipient,event):
            # A non-reply message is still unread until its actual receiving
            # actor settles the exact signed source. The normal backlog
            # fence cannot be bypassed by needs_reply=False.
            msg=next(item for item in recipient.inbox()["result"]["messages"] if item["id"]==event)
            self.assertFalse(msg["can_reply"])
            receipt=recipient.acknowledge(event,source=msg["source"])["result"]
            self.assertEqual(receipt["event"],event)
        for i in range(10):
            sender,recipient,target=(q.bob,q.ada,self.peer) if i%2==0 else (q.ada,q.bob,self.actor)
            receipt=sender.post(target,f"Pair check {i}.",operation=f"pair-history-{i}",needs_reply=False)["result"]
            originals.append(receipt["event"])
            acknowledge(recipient,receipt["event"])
        changed=q.bob.post(self.peer,"Pair check corrected.",supersedes=originals[0],
                           operation="pair-history-corrected",needs_reply=False)["result"]["event"]
        acknowledge(q.ada,changed)
        others.append(q.bob.post(q.ids["Dan"],"Pair check unrelated.",operation="pair-history-foreign")["result"]["event"])
        return originals,changed,others

    def read_pages(self):
        q=self.q
        pages=[]
        before=0
        while True:
            page=q.bob.history("pair",person=self.peer,limit=4,before=before)
            pages.append(page)
            if not page["before"]:
                break
            self.assertTrue(not before or page["before"]<before)
            before=page["before"]
            self.assertLess(len(pages),5)
        return dict(pages=pages,
                    sent=q.bob.history("pair",person=self.peer,direction="sent",limit=20),
                    received=q.bob.history("pair",person=self.peer,direction="received",limit=20))

    def measured(self,read,label):
        full_names=[]
        pair_names=[]
        all_names=history._names
        selected=getattr(history,"_pair_names",None)
        def names(*args,**kwargs):
            result=all_names(*args,**kwargs)
            if kwargs.get("ids") is None:
                full_names.append(len(result))
            return result
        def pair(*args,**kwargs):
            result=selected(*args,**kwargs)
            pair_names.append(set(result))
            return result
        with patch.object(history,"_names",side_effect=names), \
                (patch.object(history,"_pair_names",side_effect=pair) if selected else nullcontext()), measure_reads() as work:
            page=read()
        counts=dict(label=label,queries=len(work.statements),blocks=work.blocks,
                    full_reads=len(full_names),full_names=sum(full_names),selected=[len(n) for n in pair_names])
        print("PAIR_HISTORY_SCOPE_MEASURE",json.dumps(counts),flush=True)
        if os.environ["PAIR_HISTORY_LANE"]=="candidate":
            self.assertEqual(full_names,[],counts)
            self.assertEqual(len(pair_names),len(page["pages"])+2)
            self.assertTrue(all(n=={"owner",self.actor,self.peer} for n in pair_names),pair_names)
        else:
            self.assertEqual(len(full_names),len(page["pages"])+2)
            self.assertEqual(pair_names,[])
        return page,counts

    def add_roster(self,start,end):
        q=self.q
        with q.team.db() as db:
            db.execute("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,
                    personality,interests,active,created_at)
                SELECT 'history-pair-scale-'||i,'coordinator','studio','staff','Unrelated '||i,
                    'Unrelated','Global','','',1,1 FROM generate_series(%s::integer,%s::integer) i""",(start,end))
            db.execute("""INSERT INTO org_arrivals(batch,state,member,reference,invite_hash,expires,identity,public_key)
                SELECT %s,'placed','history-pair-scale-'||i,'history-pair-scale-'||i,'old',1,
                    'history-pair-scale-'||i,'key-'||i FROM generate_series(%s::integer,%s::integer) i""",(q.team.batch,start,end))
            if start==1:
                # A display label can equal another member's opaque ID;
                # exact current identity must still select that peer.
                db.execute("UPDATE org_members SET name=%s WHERE id='history-pair-scale-1'",(self.peer,))
            db.execute("ANALYZE org_members,org_arrivals")

    def test_exact_signed_pair_pages_sparse_1000_4096_and_reference_parity(self):
        q=self.q
        originals,changed,others=self.post_pair()
        with q.team.db() as db:
            owner=store.event(db,q.team.now,"owner","message","Owner context","Owner note.",
                              peer=self.actor,notify=True)
        room=q.create()
        q.join(room,q.ada,q.bob,"history-pair-group")
        group=q.ada.chat.post(q.ada.chat.get(room),"Group note.",operation="history-pair-group-note")["event_id"]
        owner_page=q.bob.history(person="owner",limit=20)
        group_page=q.bob.history(person="Ada",group=str(room),limit=20)
        self.assertIn(owner,{r["id"] for r in owner_page["items"]})
        with store.database(q.team.path) as db:
            direct=history.page(db,q.team.now,self.actor,"",direct_only=True,limit=20,wire=True)
        self.assertEqual(direct,owner_page)
        self.assertIn(group,{r["id"] for r in group_page["items"]})
        sparse,small=self.measured(self.read_pages,"sparse")
        pages=sparse["pages"]
        records=[item for page in pages for item in page["items"]]
        self.assertEqual([r["id"] for r in records],list(reversed([*originals,changed])))
        self.assertEqual([r["id"] for r in sparse["sent"]["items"]],list(reversed([*originals[::2],changed])))
        self.assertEqual([r["id"] for r in sparse["received"]["items"]],list(reversed(originals[1::2])))
        self.assertTrue(all(r["thread"]==org_chat.pair(self.actor,self.peer) for r in records))
        self.assertTrue(all(r["name"]==("Bob" if r["sender"]==self.actor else "Ada") for r in records))
        by_id={r["id"]:r for r in records}
        self.assertEqual(by_id[originals[0]]["superseded_by"],changed)
        self.assertEqual(by_id[changed]["supersedes"],originals[0])
        self.assertFalse(set(others)&set(by_id))
        self.assertEqual(q.bob.history("pair",person="Ada",limit=4),pages[0])
        self.assertEqual(q.bob.history("pair",person="not-a-current-name",limit=4),dict(items=[],before=0))
        self.add_roster(1,1000)
        medium,work1000=self.measured(self.read_pages,"1000")
        self.assertEqual(medium,sparse)
        self.add_roster(1001,4096)
        dense,work4096=self.measured(self.read_pages,"4096")
        self.assertEqual(dense,sparse)
        self.assertEqual(q.bob.history("pair",person="Ada",limit=4),pages[0])
        self.assertEqual(q.bob.history(person="owner",limit=20),owner_page)
        self.assertEqual(q.bob.history(person="Ada",group=str(room),limit=20),group_page)
        print("PAIR_HISTORY_SCOPE_PARITY",json.dumps(dict(ids=list(by_id),blocks=[small["blocks"],work1000["blocks"],work4096["blocks"]],
                     names=[small["full_names"],work1000["full_names"],work4096["full_names"]])),flush=True)

    def test_retired_reader_unknown_and_ambiguity_fallback(self):
        q=self.q
        dan,cam=q.ids["Dan"],q.ids["Cam"]
        dan_event=q.bob.post(dan,"Current colleague note.",operation="pair-history-reader")["result"]["event"]
        cam_event=q.bob.post(cam,"Current colleague note.",operation="pair-history-retired")["result"]["event"]
        self.assertEqual([r["id"] for r in q.bob.history(person=dan)["items"]],[dan_event])
        self.assertEqual([r["id"] for r in q.bob.history(person=cam)["items"]],[cam_event])
        with q.team.db() as db:
            db.execute("INSERT INTO org_reading(member_id) VALUES(%s)",(dan,))
        self.assertEqual(q.bob.history(person=dan),dict(items=[],before=0))
        self.assertEqual(q.bob.history(person="Dan"),dict(items=[],before=0))
        # An unavailable literal ID may still be a different active
        # colleague's display label. Preserve full-name fallback.
        active_event=q.ada.post(self.actor,"Current reporting colleague.",operation="pair-history-fallback")["result"]["event"]
        with q.team.db() as db:
            db.execute("UPDATE org_members SET name=%s WHERE id=%s",(dan,self.peer))
        fallback=q.bob.history(person=dan)["items"]
        self.assertEqual([r["id"] for r in fallback],[active_event])
        self.assertEqual(fallback[0]["name"],dan)
        with q.team.db() as db:
            store.retire(db,q.team.now,store.member(db,cam),"Retired.",False,owner=True)
        for selector in (cam,"Cam","unknown-person"):
            self.assertEqual(q.bob.history(person=selector),dict(items=[],before=0))
        with q.team.db() as db:
            db.execute("UPDATE org_members SET name=%s WHERE id=%s",(cam,self.peer))
        fallback=q.bob.history(person=cam)["items"]
        self.assertEqual([r["id"] for r in fallback],[active_event])
        self.assertEqual(fallback[0]["name"],cam)
        # Current roster allocation normally reserves unique name keys.
        # Preserve the resolver's defensive ambiguity and exact ID rule
        # without creating an impossible duplicate current placement.
        self.assertIsNone(history._resolve("Shared",{"a":"Shared","b":"shared"}))
        self.assertEqual(history._resolve("a",{"a":"Exact current ID","b":"a"}),"a")
