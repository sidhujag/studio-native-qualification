"""Exact signed channel status under unrelated nested live conversation routes."""
from unittest import TestCase
from studio import org_chat, org_groups, org_replies
from tests import test_agent_chat as chat
from tests.borrowed_fixture import setup_fixture
from tests.native_pg_metrics import measure_reads
from tests.native_signed_checks import advance_identity

class NestedRoomScope(TestCase):
    def test_signed_exact_room_preserves_nested_return_without_other_room_routes(self):
        f=setup_fixture(self,chat.Channels())
        room=f.create()
        f.join(room,f.ada,f.bob,"selected-bob")
        other=f.ada.chat.create("Other nested discussion",operation="other-nested-room")["group_id"]
        f.join(other,f.ada,f.bob,"other-nested-bob")
        f.join(other,f.ada,f.cam,"other-nested-cam")
        root=f.ada.chat.post(f.ada.chat.get(room),"Selected root.",operation="selected-nested-root",
                             mentions=[f.ids["Bob"]])["event_id"]
        unrelated=f.ada.chat.post(f.ada.chat.get(other),"Other root.",operation="other-nested-root",
                                  mentions=[f.ids["Bob"]])["event_id"]
        now=f.team.now
        revision=f.ada.chat.get(other)["revision"]
        with f.team.db() as db:
            # Actual route parent and author bind these distinct nested
            # questions to their exact original rooms.
            child=org_chat.post(db,now,dict(group_id=other,revision=revision,
                body="Selected nested return.",mentions=[f.ids["Cam"]]),actor=f.ids["Bob"],
                question=dict(event=root))["event_id"]
            other_child=org_chat.post(db,now,dict(group_id=other,revision=revision,
                body="Other nested return.",mentions=[f.ids["Cam"]]),actor=f.ids["Bob"],
                question=dict(event=unrelated))["event_id"]
            samples=[dict(db.execute("SELECT * FROM org_events WHERE id=%s",(key,)).fetchone())
                     for key in (unrelated,other_child)]
            self.assertEqual(tuple(db.execute("SELECT room,question FROM org_chat_routes WHERE event=%s AND member=%s",
                (other_child,f.ids["Cam"])).fetchone()),(other,unrelated))
        expected_view=f.ada.chat.get(room)
        previous=0
        def seed(scale):
            nonlocal previous
            with f.team.db() as db:
                # Bulk equivalent of these same two accepted route/event
                # shapes in the unrelated room, preserving exact author,
                # member, group and linked parent for every root and child.
                base=db.execute("SELECT max(id) FROM org_events").fetchone()[0]
                events=[]
                roots=[]
                children=[]
                for i in range(scale-previous):
                    a,b=base+2*i+1,base+2*i+2
                    events.extend([dict(samples[0],id=a),dict(samples[1],id=b)])
                    roots.append((a,f.ids["Bob"],other))
                    children.append((b,f.ids["Cam"],other,a))
                db.executemany("INSERT INTO org_events("+",".join(samples[0])+") VALUES("+",".join("%("+k+")s" for k in samples[0])+")",events)
                advance_identity(db,"org_events")
                db.executemany("INSERT INTO org_chat_log(event_id,thread,inferred) VALUES(%s,%s,0)",
                               ((e["id"],f"group:{other}") for e in events))
                db.executemany("INSERT INTO org_chat_routes(event,member,room) VALUES(%s,%s,%s)",roots)
                db.executemany("INSERT INTO org_chat_routes(event,member,room,question) VALUES(%s,%s,%s,%s)",children)
                db.execute("ANALYZE org_chat_routes,org_chat_log,org_events")
            previous=scale
        def cte(plan):
            if plan.get("Subplan Name")=="CTE open_routes":
                yield plan["Actual Rows"]
            for part in plan.get("Plans",[]):
                yield from cte(part)
        def report(label,scale,work):
            rows=[n for plan in work.plans for n in cte(plan)]
            print("NESTED_ROOM_SCOPE",label,scale,rows,work.blocks,flush=True)
            self.assertTrue(rows,(label,scale,work.statements))
            def nodes(plan):
                if plan.get("Relation Name") in ("org_chat_routes","org_events"):
                    yield (plan.get("Node Type"),plan.get("Relation Name"),plan.get("Index Name"),plan.get("Actual Rows"),plan.get("Actual Loops"),plan.get("Shared Hit Blocks"),plan.get("Shared Read Blocks"))
                for part in plan.get("Plans",[]):yield from nodes(part)
            if scale in (0,4096):
                print("NESTED_ROOM_PLAN",label,scale,[n for plan in work.plans if list(cte(plan)) for n in nodes(plan)],flush=True)
            return rows,work.blocks
        for scale in (0,64,256,512,4096):
            if scale:seed(scale)
            with measure_reads() as work:
                current=f.ada.chat.get(room)
            report("signed-get",scale,work)
            self.assertEqual(current,expected_view)
            with f.team.db() as db:
                all_routes=org_replies.pending(db,now,include_waiting=True,group_status=True)
                expected=[dict(r) for r in all_routes if room in (r["room"],r["return_room"])]
                with measure_reads() as direct:
                    selected=org_replies.pending(db,now,include_waiting=True,group_status=True,rooms=[room])
                report("direct-pending",scale,direct)
                self.assertEqual([dict(r) for r in selected],expected)
                self.assertEqual({r["event"] for r in selected},{root,child})
                self.assertEqual(org_groups.groups(db,now,[room]),{room:org_groups.groups(db,now)[room]})
        self.assertRaises(ValueError,f.dan.chat.get,room)
        with f.team.db() as db:
            revision=db.execute("SELECT revision FROM org_chat_groups WHERE id=%s",(room,)).fetchone()[0]
            org_chat.post(db,now,dict(group_id=room,revision=revision,body="Revised selected source.",
                supersedes=root),actor=f.ids["Ada"],passive=True)
            self.assertEqual(org_replies.pending(db,now,include_waiting=True,group_status=True,rooms=[room]),[])
        admin,member=f.ada.chat.get(room),f.bob.chat.get(room)
        self.assertEqual((admin["members"],admin["checkpoint"]),(member["members"],member["checkpoint"]))
