"""Real signed callback replay scope and work on disposable PG19."""
import json
import os
from unittest import TestCase
from unittest.mock import patch

from studio import org_app_chat, org_chat_sources, org_interactive, org_peer_access, org_store as store
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import measure_reads
from tests.test_agent_chat import Channels


class CallbackScope(TestCase):
    def setUp(self):
        self.q=setup_fixture(self,Channels())
        self.bob=self.q.bob
        self.actor=self.q.ids["Bob"]

    def dm_card(self):
        q=self.q
        with q.team.db() as db:
            parent=store.event(db,q.team.now,"owner","message","Callback review","Choose the next item.",
                               peer=self.actor,notify=True)
        msg=next(m for m in self.bob.inbox()["result"]["messages"] if m["id"]==parent)
        body={k:v for k,v in q.attachment("Bob").items() if k in ("title","text","data","actions")}
        event=self.bob.reply(parent,source=msg["source"],attachment=body,reply_card=msg["reply_card"])["result"]["event"]
        return parent,event

    def dm_responses(self,key,count):
        q=self.q
        with q.team.db() as db:
            owner=org_app_chat._View(db,q.team.now,None,"owner").exact(key)
            self.assertTrue(owner["can_respond"])
            for i in range(count):
                result=org_app_chat.dispatch(db,q.team.now,None,"owner",
                    dict(action="respond",event=key,stamp=owner["stamp"],button="choose",
                         values=dict(note=f"Private choice {i}",count=0),request_id=f"callback_scope_dm_{i}"))
                self.assertEqual(result,dict(event=key,submitted=True))

    def group_card(self,room,operation):
        return self.bob.chat.interactive(self.bob.chat.get(room),self.q.attachment("Bob"),
                                         operation=operation)["event_id"]

    def group_responses(self,keys,agent,count):
        for key in keys:
            card=agent.chat.card(key)
            self.assertTrue(card["can_respond"])
            for i in range(count):
                agent.chat.respond(card,"choose",dict(note=f"Group choice {i}",count=0),
                                   operation=f"callback-scope-group-{key}-{i}")

    def measured(self,read,*,label):
        full_rows=[]
        callback_rows=[]
        original_roster=org_peer_access._full_roster
        original_visible=org_interactive.event_visible
        def full(*args,**kwargs):
            roster=original_roster(*args,**kwargs)
            full_rows.append(len(roster[0]))
            return roster
        def visible(*args,**kwargs):
            before=len(full_rows)
            scope=kwargs.get("scope")
            answer=original_visible(*args,**kwargs)
            callback_rows.append(dict(current=bool(answer),narrow=scope.narrow if scope is not None else None,
                                      whole_reads=len(full_rows)-before))
            return answer
        with patch.object(org_peer_access,"_full_roster",side_effect=full), \
                patch.object(org_interactive,"event_visible",side_effect=visible), measure_reads() as work:
            page=read()
        metrics=dict(label=label,queries=len(work.statements),blocks=work.blocks,
                     whole_reads=len(full_rows),whole_rows=sum(full_rows),callbacks=callback_rows)
        print("CALLBACK_SCOPE_MEASURE",json.dumps(metrics),flush=True)
        self.assertEqual(len(callback_rows),9)
        self.assertTrue(all(r["current"] for r in callback_rows))
        if os.environ["CALLBACK_LANE"]=="candidate":
            self.assertTrue(all(r["narrow"] and r["whole_reads"]==0 for r in callback_rows),metrics)
        else:
            # Actual parent expands once at replay and once per group callback.
            self.assertEqual(sum(r["whole_reads"] for r in callback_rows),6,metrics)
            self.assertTrue(all(not r["narrow"] for r in callback_rows),metrics)
        return page,metrics

    def test_signed_callback_replay_sparse_dense_and_original_source_lifecycle(self):
        q=self.q
        room=q.create()
        q.join(room,q.ada,self.bob,"callback-scope-bob")
        q.join(room,q.ada,q.cam,"callback-scope-cam")
        keys=[self.group_card(room,f"callback-card-{i}") for i in range(2)]
        parent,dm=self.dm_card()
        after=dm
        self.group_responses(keys,q.cam,3)
        self.dm_responses(dm,3)
        sparse,small=self.measured(lambda:self.bob.events(after=after,limit=20),label="sparse_page")
        events=sparse["events"]
        self.assertEqual([e["coordination"]["object"] for e in events],
                         [f"card:{key}" for key in keys for _ in range(3)]+[f"card:{dm}"]*3)
        ids=[e["id"] for e in events]
        group_ids,dm_ids=ids[:6],ids[6:]
        self.assertTrue(all(e["coordination"]["facts"]["values"]["count"]==0 for e in events))
        self.assertTrue(all(e["coordination"]["facts"]["values"]["note"]==f"Group choice {i}"
                            for i,e in zip([0,1,2]*2,events[:6])))
        self.assertTrue(all(e["coordination"]["facts"]["values"]["note"]==f"Private choice {i}"
                            for i,e in enumerate(events[6:])))
        stamps,small_stamps=self.measured(lambda:self.bob.event_stamps(ids),label="sparse_stamps")
        self.assertEqual(set(stamps),set(ids))
        for peer in (q.ada,q.cam,q.lead):
            self.assertEqual(peer.event_stamps(ids),{})
        # Same established synthetic live-roster population as the adjacent
        # native signed channel get/list scaling witnesses. No extra actors
        # are in either original group or the private author/owner exchange.
        count=1000
        with q.team.db() as db:
            db.execute("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,
                    personality,interests,active,created_at)
                SELECT 'callback-scale-'||i,'coordinator','studio','staff','Unrelated '||i,
                    'Unrelated','Global','','',1,1 FROM generate_series(1,%s) i""",(count,))
            db.execute("""INSERT INTO org_arrivals(batch,state,member,reference,invite_hash,expires,identity,public_key)
                SELECT %s,'placed','callback-scale-'||i,'callback-scale-'||i,'old',1,
                    'callback-scale-'||i,'key-'||i FROM generate_series(1,%s) i""",(q.team.batch,count))
            db.execute("ANALYZE org_members,org_arrivals")
        dense,large=self.measured(lambda:self.bob.events(after=after,limit=20),label="dense_page")
        dense_stamps,large_stamps=self.measured(lambda:self.bob.event_stamps(ids),label="dense_stamps")
        self.assertEqual(dense,sparse)
        self.assertEqual(dense_stamps,stamps)
        print("CALLBACK_SCOPE_EXACT_PARITY",json.dumps(dict(ids=ids,dense=count,
                         sparse_blocks=[small["blocks"],small_stamps["blocks"]],
                         dense_blocks=[large["blocks"],large_stamps["blocks"]])),flush=True)
        # Sender departure, archive and form expiry do not unsend the
        # already committed response to its still-current receiving author.
        q.cam.chat.leave(q.cam.chat.get(room),operation="callback-scope-sender-leave")
        q.owner_group(room,"archive_group")
        q.team.now+=3601
        self.assertEqual(self.bob.event_stamps(ids),stamps)
        q.owner_group(room,"restore_group")
        # Losing the receiving author's exact stay does retire group callbacks.
        q.ada.chat.remove(q.ada.chat.get(room),self.actor,operation="callback-scope-receiver-remove")
        self.assertEqual(self.bob.event_stamps(ids),{k:stamps[k] for k in dm_ids})
        # The unrelated dense roster now spans contact pages. Select the
        # exact current recipient, not the first default contact page.
        contact,=q.ada.chat.contacts(ids=[self.actor])["items"]
        self.assertEqual(contact["id"],self.actor)
        joined=q.ada.chat.invite(q.ada.chat.get(room),contact,operation="callback-scope-receiver-return")
        invitation=next(x for x in self.bob.chat.invitations()["items"] if x["id"]==joined["invitation"])
        self.bob.chat.accept(invitation,operation="callback-scope-receiver-return-accept")
        self.assertEqual(self.bob.event_stamps(ids),{k:stamps[k] for k in dm_ids})
        # Owner correction retires the exact original private source.
        with q.team.db() as db:
            correction=store.event(db,q.team.now,"owner","message","Correction","Do not choose.",
                                    peer=self.actor,notify=True)
            org_chat_sources.add(db,q.team.now,"owner",correction,parent)
        self.assertEqual(self.bob.event_stamps(ids),{})

    def test_current_receiver_role_and_invitation_boundaries(self):
        q=self.q
        room=q.create()
        q.join(room,q.ada,self.bob,"callback-scope-role-bob")
        key=self.group_card(room,"callback-role-original")
        self.group_responses([key],q.ada,1)
        event,=[e["id"] for e in q.callbacks(self.bob) if e["coordination"]["object"]==f"card:{key}"]
        # create() is deliberately idempotent with a fixed operation key;
        # a distinct genuine room needs its own title and operation.
        other=q.ada.chat.create("Second callback invitation",operation="callback-scope-invite-room")["group_id"]
        self.assertNotEqual(other,room)
        invite=q.invite(other,q.ada,self.bob,"callback-scope-invite")["invitation"]
        exact=self.bob.event_stamps([event,invite])
        self.assertEqual(set(exact),{event,invite})
        self.assertEqual(q.cam.event_stamps([event,invite]),{})
        # A fresh unrelated colleague role does not change this source.
        with q.team.db() as db:
            db.execute("UPDATE org_members SET role='Changed unrelated role' WHERE id=%s",(q.ids["Dan"],))
        self.assertEqual(self.bob.event_stamps([event,invite]),exact)
        # The actual receiving author's role generation is part of both
        # original current grants. Restoring the spelling cannot revive them.
        with q.team.db() as db:
            role=store.member(db,self.actor)["role"]
            db.execute("UPDATE org_members SET role='New receiver role' WHERE id=%s",(self.actor,))
        self.assertEqual(self.bob.event_stamps([event,invite]),{})
        with q.team.db() as db:
            db.execute("UPDATE org_members SET role=%s WHERE id=%s",(role,self.actor))
        self.assertEqual(self.bob.event_stamps([event,invite]),{})
        new=self.group_card(room,"callback-role-current")
        self.group_responses([new],q.ada,1)
        fresh,=[e["id"] for e in q.callbacks(self.bob) if e["coordination"]["object"]==f"card:{new}"]
        self.assertEqual(set(self.bob.event_stamps([event,invite,fresh])),{fresh})
        q.team.share(False)
        self.assertEqual(self.bob.event_stamps([event,invite,fresh]),{})
        q.team.share(True)
        self.assertEqual(self.bob.event_stamps([event,invite,fresh]),{})
