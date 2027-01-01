"""Qualification-only native paired pressure for exact coordination projections."""
from unittest import TestCase
from unittest.mock import patch

from studio import agent_messages, cloud_updates, org_coord_events as coord, org_peer_access as access, org_roster, org_updates
from tests.borrowed_fixture import setup_fixture
from tests.native_signed_checks import measured, assert_read_only
from tests.test_peer_tasks import Tasks, need
from tests.test_agent_chat import Channels


def dense(p):
    with p.db() as db:
        db.execute("SELECT set_config('studio.watch','off',true)")
        actors=[f"unrelated-lease-pressure-{i:05d}" for i in range(4096)]
        db.executemany(org_roster._INSERT,((a,"coordinator","studio","staff",
            f"Unrelated current worker {i}","Reviewer","Global","","",p.now) for i,a in enumerate(actors)))
        db.executemany("""INSERT INTO org_arrivals(batch,state,member,identity,public_key,reference,
            invite_hash,expires,placed) VALUES(%s,'placed',%s,%s,%s,%s,'fixture',%s,%s)""",
            ((p.batch,a,f"{i+10000:064x}",f"{i+20000:064x}",f"{i+30000:032x}",
              p.now+3600,p.now) for i,a in enumerate(actors)))
        db.execute("ANALYZE org_members,org_arrivals")


class Pressure(TestCase):
    def test_many_exact_current_lease_sources(self):
        f=setup_fixture(self,Tasks())
        p=f.p
        bob,dan=f.bob.sync()["actor"],f.dan.sync()["actor"]
        grant=f.dan.sync()["grant"]
        events=[]
        for i in range(12):
            key=f.post(f.bob,dict(need(exclusive=True),title=f"Independent current reservation {i}"))
            claim=f.dan.claim(key,grant=grant,operation=f"pressure-lease-{i}",seconds=300)
            with p.db() as db:
                value=db.execute("""SELECT event,payload FROM org_coord_events
                    WHERE payload::jsonb->>'type'='work.lease'
                    AND payload::jsonb->>'object'=%s ORDER BY event DESC LIMIT 1""",
                    (f"work:{key}",)).fetchone()
            self.assertIsNotNone(value)
            events.append(value["event"])
        self.assertEqual(len(set(events)),12)

        items,roster=coord.items,access._roster_projection
        def sample(label,client):
            recorded=[]
            def observe(db,now,applicant,after,limit,*,scope,ids=None):
                rows,work,sql=[],[],[]
                def project(db,actors=None):
                    value=roster(db,actors)
                    rows.append((None if actors is None else len(actors),len(value[0])))
                    return value
                with measured(db,work=work,sql=sql), patch.object(access,"_roster_projection",side_effect=project):
                    value=list(items(db,now,applicant,after,limit,scope=scope,ids=ids))
                assert_read_only(sql)
                print("MANY_LEASE_PRESSURE",label,len(value),rows,len(sql),sum(work),flush=True)
                recorded.append(value)
                return value
            with patch.object(coord,"items",side_effect=observe):
                stamps=agent_messages.event_stamps(client.agent,p.exchange,events)
            self.assertEqual(set(stamps),set(events))
            self.assertEqual(len(recorded),1)
            self.assertEqual({e["id"] for e in recorded[0]},set(events))
            return stamps,recorded[0]
        first=[sample("small-"+n,c) for n,c in (("author",f.bob),("holder",f.dan))]
        self.assertEqual(first[0][1],first[1][1])
        dense(p)
        again=[sample("dense-"+n,c) for n,c in (("author",f.bob),("holder",f.dan))]
        self.assertEqual(first,again)
        for client in (f.ada,f.cam,f.aster):
            from studio import agent_arrival
            self.assertEqual(agent_arrival.call(client.agent,"status",{},p.exchange)["state"],"placed")
            self.assertEqual(agent_messages.event_stamps(client.agent,p.exchange,events),{})

    def test_varied_exact_current_lease_sources(self):
        from studio import agent_arrival
        f=setup_fixture(self,Tasks())
        p=f.p
        clients={"bob":f.bob,"dan":f.dan,"cam":f.cam,"ada":f.ada,"aster":f.aster}
        pairs=[("bob","dan"),("bob","cam"),("bob","dan"),("ada","dan"),("bob","dan")]
        keys=[]
        for i,(author,holder) in enumerate(pairs):
            a,h=clients[author],clients[holder]
            key=f.post(a,dict(need(exclusive=True),title=f"Varied current reservation {i}"))
            h.claim(key,grant=h.sync()["grant"],operation=f"varied-lease-{i}",seconds=300)
            with p.db() as db:
                event=db.execute("""SELECT event FROM org_coord_events
                    WHERE payload::jsonb->>'type'='work.lease' AND payload::jsonb->>'object'=%s
                    ORDER BY event DESC LIMIT 1""",(f"work:{key}",)).fetchone()
            self.assertIsNotNone(event)
            keys.append(event[0])
        self.assertEqual(len(set(keys)),len(pairs))
        for client in clients.values():
            self.assertEqual(agent_arrival.call(client.agent,"status",{},p.exchange)["state"],"placed")
        items,roster=coord.items,access._roster_projection
        def sample(label,name,expected):
            observations=[]
            def observe(db,now,applicant,after,limit,*,scope,ids=None):
                work,sql,rows=[],[],[]
                def project(db,actors=None):
                    value=roster(db,actors)
                    rows.append((None if actors is None else len(actors),len(value[0])))
                    return value
                with measured(db,work=work,sql=sql),patch.object(access,"_roster_projection",side_effect=project):
                    value=list(items(db,now,applicant,after,limit,scope=scope,ids=ids))
                assert_read_only(sql)
                print("VARIED_LEASE_PRESSURE",label,name,len(value),rows,len(sql),sum(work),flush=True)
                observations.extend(value)
                return value
            with patch.object(coord,"items",side_effect=observe):
                stamps=agent_messages.event_stamps(clients[name].agent,p.exchange,keys)
            self.assertEqual(set(stamps),expected)
            self.assertEqual({e["id"] for e in observations},expected)
            return stamps,observations
        expected={name:{key for key,pair in zip(keys,pairs) if name in pair} for name in clients}
        small={name:sample("small",name,wanted) for name,wanted in expected.items()}
        dense(p)
        loaded={name:sample("dense",name,wanted) for name,wanted in expected.items()}
        self.assertEqual(small,loaded)
        bob=f.bob.sync()["actor"]
        with p.db() as db:
            db.execute("UPDATE org_members SET role='Changed current author' WHERE id=%s",(bob,))
        # This role change retires only Bob's source seats, not Ada's
        # independent signed opportunity held by Dan.
        remaining={name:({keys[3]} if name in ("ada","dan") else set()) for name in clients}
        for name,wanted in remaining.items():
            result=sample("changed-author",name,wanted)
            if wanted:
                self.assertEqual(result[0][keys[3]],small[name][0][keys[3]])

    def test_mixed_native_channel_membership_callback(self):
        import json
        f=setup_fixture(self,Channels())
        p=f.team
        ada,bob=f.ids["Ada"],f.ids["Bob"]
        rooms=[f.ada.chat.create(f"Current exact room {i}",operation=f"pressure-room-{i}")["group_id"]
               for i in range(2)]
        for i,room in enumerate(rooms):
            f.join(room,f.ada,f.bob,operation=f"pressure-invite-{i}")
        collect,recipients=org_updates.collect,coord.recipients
        def sample(label,room):
            recorded=[]
            def observe(db,watched):
                changes=org_updates._changed(db,watched)
                if not changes.get("coord_audience"):
                    return collect(db,watched)
                self.assertIn("chat_groups",changes)
                work,sql,callbacks=[],[],[]
                def receive(db,now,event,placed):
                    i,j=len(work),len(sql)
                    values=list(recipients(db,now,event,placed))
                    callbacks.append((event,len(placed),sorted(values),len(sql)-j,sum(work[i:])))
                    return values
                with measured(db,work=work,sql=sql), patch.object(coord,"recipients",side_effect=receive):
                    result=collect(db,watched)
                assert_read_only(sql)
                self.assertEqual(len(callbacks),1)
                event,count,targets,queries,cost=callbacks[0]
                kind=json.loads(db.execute("SELECT payload FROM org_coord_events WHERE event=%s",(event,)).fetchone()[0])["type"]
                self.assertEqual(kind,"channel.membership")
                self.assertEqual(set(targets),{ada,bob})
                print("MIXED_CHANNEL_PRESSURE",label,sorted(changes),len(sql),sum(work),count,queries,cost,result,flush=True)
                recorded.append((event,result,targets))
                return result
            with patch.object(org_updates,"collect",side_effect=observe), patch.object(cloud_updates,"publish") as publish:
                f.ada.chat.remove(f.ada.chat.get(room),bob,operation=f"pressure-remove-{label}")
            publish.assert_called_once()
            self.assertEqual(len(recorded),1)
            event,result,targets=recorded[0]
            self.assertEqual(set(f.ada.event_stamps([event])),{event})
            self.assertEqual(set(f.bob.event_stamps([event])),{event})
            self.assertEqual(f.cam.event_stamps([event]),{})
            return result,targets
        first=sample("small",rooms[0])
        dense(p)
        after=sample("dense",rooms[1])
        self.assertEqual(first,after)
