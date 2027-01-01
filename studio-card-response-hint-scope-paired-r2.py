"""Actual callback journal hints, exact source and recipient, no network or provider."""
import json
import os
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from studio import org_app_chat, org_coord_events as coord, org_interactive, org_peer_access as access
from studio import org_chat_sources, org_updates, org_store as store
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import measure_reads
from tests.test_agent_chat import Channels


class CallbackHintScope(TestCase):
    def setUp(self):
        self.q=setup_fixture(self,Channels())
        self.actor=self.q.ids["Bob"]
        self.enterContext(patch.object(org_updates,"time",SimpleNamespace(time=lambda:self.q.team.now)))

    def roster(self,start,end):
        with self.q.team.db() as db:
            db.execute("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,
                    personality,interests,active,created_at)
                SELECT 'callback-hint-scale-'||i,'coordinator','studio','staff','Unrelated '||i,
                    'Unrelated','Global','','',1,1 FROM generate_series(%s::integer,%s::integer) i""",(start,end))
            db.execute("""INSERT INTO org_arrivals(batch,state,member,reference,invite_hash,expires,identity,public_key)
                SELECT %s,'placed','callback-hint-scale-'||i,'callback-hint-scale-'||i,'old',1,
                    'callback-hint-scale-'||i,'key-'||i FROM generate_series(%s::integer,%s::integer) i""",
                (self.q.team.batch,start,end))
            db.execute("ANALYZE org_members,org_arrivals")

    def dm_response(self,key,label):
        q=self.q
        q.hints.reset_mock()
        # The native workspace writer already starts the journal and calls
        # collect exactly once on its normal completion. Do not collect it
        # again manually.
        with q.team.db() as db:
            owner=org_app_chat._View(db,q.team.now,None,"owner").exact(key)
            self.assertTrue(owner["can_respond"])
            result=org_app_chat.dispatch(db,q.team.now,None,"owner",dict(action="respond",event=key,
                stamp=owner["stamp"],button="choose",values=dict(note=f"Private {label}",count=0),
                request_id=f"callback_hint_dm_{label}"))
            self.assertEqual(result,dict(event=key,submitted=True))
        q.hints.assert_called_once()
        return q.hints.call_args.args[2:]

    def group_response(self,key,label):
        q=self.q
        card=q.cam.chat.card(key)
        self.assertTrue(card["can_respond"])
        self.last_group_card=card
        q.hints.reset_mock()
        q.cam.chat.respond(card,"choose",dict(note=f"Group {label}",count=0),operation=f"callback-hint-group-{label}")
        q.hints.assert_called_once()
        return q.hints.call_args.args[2:]

    def measured(self,run,label):
        q=self.q
        metrics=[]
        events=[]
        orig=coord.recipients
        original_roster=access._full_roster
        original_visible=org_interactive.event_visible
        def recipients(db,now,event,placed):
            whole=[]
            observed=[]
            def full(*args,**kw):
                result=original_roster(*args,**kw)
                whole.append(len(result[0]))
                return result
            def visible(*args,**kw):
                applicant=args[2]
                result=original_visible(*args,**kw)
                scope=kw["scope"]
                observed.append(dict(actor=applicant["member"],current=bool(result),narrow=scope.narrow,
                                     owner=scope.owner))
                return result
            with patch.object(access,"_full_roster",side_effect=full), \
                    patch.object(org_interactive,"event_visible",side_effect=visible),measure_reads() as work:
                answer=list(orig(db,now,event,placed))
            self.assertEqual(answer,[self.actor])
            self.assertEqual(observed,[dict(actor=self.actor,current=True,owner=True,
                                           narrow=os.environ["CALLBACK_HINT_LANE"]=="candidate")])
            metrics.append(dict(whole_reads=len(whole),whole_rows=sum(whole),queries=len(work.statements),blocks=work.blocks))
            events.append(event)
            yield from answer
        with patch.object(coord,"recipients",side_effect=recipients):
            result=run()
        self.assertEqual(result,("",{self.actor:"chat"}))
        self.assertEqual(len(metrics),1)
        if os.environ["CALLBACK_HINT_LANE"]=="candidate":
            self.assertEqual(metrics[0]["whole_reads"],0)
        else:
            self.assertGreater(metrics[0]["whole_rows"],0)
        print("CALLBACK_HINT_SCOPE",json.dumps(dict(label=label,event=events[0],**metrics[0])),flush=True)
        return events[0],metrics[0]

    def hints(self,keys):
        q=self.q
        with store.database(q.team.path) as db:
            placed=org_updates._placed(db,actors=[self.actor])
            return {key:list(coord.recipients(db,q.team.now,key,placed)) for key in keys}

    def test_signed_group_and_owner_callback_hints_sparse_dense_and_current_lifecycle(self):
        q=self.q
        room=q.create()
        q.join(room,q.ada,q.bob,"callback-hint-bob")
        q.join(room,q.ada,q.cam,"callback-hint-cam")
        group=q._callback_scope_group_card(room,"callback-hint-group")
        parent,dm=q._callback_scope_dm_card()
        q.hints.reset_mock()
        # Reading a card alone creates no new response or notification.
        q.cam.chat.card(group)
        q.hints.assert_not_called()
        gm=[];dmids=[];results=[]
        for label,start,end in (("sparse",0,0),("1000",1,1000),("4096",1001,4096)):
            if start:
                self.roster(start,end)
            g,gwork=self.measured(lambda:self.group_response(group,label),label+"-group")
            d,dwork=self.measured(lambda:self.dm_response(dm,label),label+"-dm")
            gm.append(g);dmids.append(d);results.append((gwork,dwork))
        keys=gm+dmids
        self.assertEqual(self.hints(keys),{k:[self.actor] for k in keys})
        stamps=q.bob.event_stamps(keys)
        self.assertEqual(set(stamps),set(keys))
        page=q.bob.events(after=min(keys)-1,limit=20)
        self.assertEqual([m["id"] for m in page["events"] if m["kind"]=="coordination" and m["id"] in keys],sorted(keys))
        self.assertEqual(q.cam.event_stamps(keys),{})
        # The previous response receipt is not a second wake.
        q.hints.reset_mock()
        q.cam.chat.respond(self.last_group_card,"choose",dict(note="Group 4096",count=0),operation="callback-hint-group-4096")
        q.hints.assert_not_called()
        # Sender departure or archive does not unsend a committed response.
        q.cam.chat.leave(q.cam.chat.get(room),operation="callback-hint-sender-leave")
        q.owner_group(room,"archive_group")
        self.assertEqual(self.hints(keys),{k:[self.actor] for k in keys})
        self.assertEqual(q.bob.event_stamps(keys),stamps)
        q.owner_group(room,"restore_group")
        # Receiver departure and genuine rejoin never revive the old stay.
        q.ada.chat.remove(q.ada.chat.get(room),self.actor,operation="callback-hint-receiver-out")
        self.assertEqual(self.hints(keys),{k:[] if k in gm else [self.actor] for k in keys})
        contact,=q.ada.chat.contacts(ids=[self.actor])["items"]
        invitation=q.ada.chat.invite(q.ada.chat.get(room),contact,operation="callback-hint-receiver-in")["invitation"]
        item=next(x for x in q.bob.chat.invitations()["items"] if x["id"]==invitation)
        q.bob.chat.accept(item,operation="callback-hint-receiver-accept")
        self.assertEqual(self.hints(keys),{k:[] if k in gm else [self.actor] for k in keys})
        # Owner correction retires the actual private source.
        with q.team.db() as db:
            correction=store.event(db,q.team.now,"owner","message","Correction","Do not choose.",
                                   peer=self.actor,notify=True)
            org_chat_sources.add(db,q.team.now,"owner",correction,parent)
        self.assertEqual(self.hints(keys),{k:[] for k in keys})
        self.assertEqual(q.bob.event_stamps(keys),{})
        # A later genuine private callback is independently eligible until
        # the receiving seat retires. It cannot wake a retired placement.
        _,new=q._callback_scope_dm_card()
        fresh,_=self.measured(lambda:self.dm_response(new,"new"),"new-dm")
        self.assertEqual(self.hints([fresh]),{fresh:[self.actor]})
        with q.team.db() as db:
            store.retire(db,q.team.now,store.member(db,self.actor),"Retired.",False,owner=True)
        self.assertEqual(self.hints([fresh]),{fresh:[]})
        print("CALLBACK_HINT_SCOPE_PARITY",json.dumps(dict(keys=keys,results=results)),flush=True)
