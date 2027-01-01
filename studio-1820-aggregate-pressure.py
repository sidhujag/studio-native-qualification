from tests.test_replay_route_pages import ChronologicalRoutes, cte_rows, old_replay, measure_reads, perf_counter, median
from studio import org_replies
from unittest.mock import patch


def samples(sample):
    with old_replay(): old=sample()
    return dict(old=old,filtered=sample())


class ReplayRoutePressure(ChronologicalRoutes):
    def test_pressure(self):
        f=self.fixture()
        room=f.room(["coordinator",f.member])
        f.post(room,"Initial current group.")
        with f.team.db() as db:
            base=db.execute("SELECT max(id) FROM org_events").fetchone()[0]
        seeded=0
        for n in (10,100,1000,10000):
            with f.team.db() as db:
                self.seed(db,f,room,n-seeded)
                db.execute("ANALYZE org_chat_routes")
                db.execute("ANALYZE org_events")
                db.execute("ANALYZE org_chat_log")
            seeded=n
            read=lambda:f.client.events(after=base,limit=20)
            def sample():
                read()
                with measure_reads() as work:
                    page=read()
                timings=[]
                for _ in range(3):
                    start=perf_counter();again=read();timings.append((perf_counter()-start)*1000)
                    self.assertEqual(again,page)
                return page,cte_rows(work),work.blocks,len(work.statements),round(median(timings),3)
            results=samples(sample)
            for label,result in results.items():
                self.assertEqual(result[0],results["old"][0])
                self.assertEqual([r["id"] for r in result[0]["events"]],list(range(base+1,base+min(n,20)+1)))
                self.assertEqual(result[0]["more"],n>20)
                self.assertTrue(result[1])
                if label=="old":
                    self.assertEqual(sum(result[1]),n)
                else:
                    self.assertLessEqual(sum(result[1]),min(n,21))
                print("REPLAY_COMPARE_DENSE",n,label,dict(cte=result[1],blocks=result[2],statements=result[3],ms=result[4]),flush=True)

    def test_rejected_pressure(self):
        f=self.fixture()
        from studio import org_chat
        from unittest.mock import patch
        room=f.room(["coordinator",f.member])
        with f.team.db() as db:
            old=self.seed(db,f,room,1000)
        f.act("remove_group",group_id=room,revision=1,members=[f.member])
        f.act("add_group",group_id=room,revision=2,members=[f.member])
        with f.team.db() as db:
            current=self.seed(db,f,room,22)
            db.execute("ANALYZE org_chat_routes")
            db.execute("ANALYZE org_events")
            db.execute("ANALYZE org_chat_log")

        def signed(phase,after,size):
            read=lambda:f.client.events(after=after,limit=size)
            def sample():
                read()
                with patch.object(org_replies,"pending",wraps=org_replies.pending) as pending:
                    with measure_reads() as work:
                        page=read()
                timings=[]
                for _ in range(3):
                    start=perf_counter();again=read();timings.append((perf_counter()-start)*1000)
                    self.assertEqual(again,page)
                return page,cte_rows(work),work.blocks,len(work.statements),round(median(timings),3),pending.call_count
            results=samples(sample)
            for label,result in results.items():
                self.assertEqual(result[0],results["old"][0])
                self.assertTrue(result[1])
                print("REPLAY_COMPARE_REJECTED",phase,size,label,
                      dict(cte=result[1],blocks=result[2],statements=result[3],ms=result[4],pending=result[5]),flush=True)
                if label!="old" and phase in ("prior-stay","current-only"):
                    self.assertLessEqual(max(result[1]),size+1)
                    self.assertEqual(result[5],1)
                if phase=="prior-stay" and label=="old":
                    self.assertGreaterEqual(sum(result[1]),1000)
                if phase=="superseded" and label=="filtered":
                    self.assertEqual(result[5],1)
                    self.assertLessEqual(sum(result[1]),size+1)
                if phase.startswith("mixed-") and label=="filtered":
                    rejected=int(phase.split("-")[1])
                    self.assertLessEqual(sum(result[1]),3*(size+1+rejected))

        for size in (1,20):
            self.assertEqual([v["id"] for v in self.incoming(f,old[0]-1,size+1)],current[:size+1])
            signed("prior-stay",old[0]-1,size)
            signed("current-only",current[0]-1,size)
        with f.team.db() as db:
            parent=org_chat.post(db,f.team.now,dict(group_id=room,revision=3,
                body="Original older request.",mentions=["coordinator"]),actor="owner")["event_id"]
            links=self.seed(db,f,room,1000,sender="coordinator")
            db.execute("""UPDATE org_chat_routes SET question=%s
                WHERE member=%s AND event BETWEEN %s AND %s""",(parent,f.member,links[0],links[-1]))
            org_chat.post(db,f.team.now,dict(group_id=room,revision=3,
                body="Updated older request.",supersedes=parent),actor="owner",passive=True)
            visible=self.seed(db,f,room,22)
            db.execute("ANALYZE org_chat_routes")
            db.execute("ANALYZE org_events")
            db.execute("ANALYZE org_chat_log")
        for size in (1,20):
            self.assertEqual([v["id"] for v in self.incoming(f,parent-1,size+1)],visible[:size+1])
            signed("superseded",parent-1,size)

        # Real two-level delegation. The immediate parent is not itself
        # superseded: the existing recursive authority must still reject it.
        with f.team.db() as db:
            root=org_chat.post(db,f.team.now,dict(group_id=room,revision=3,
                body="Original root request.",mentions=[f.member]),actor="owner")["event_id"]
            intermediate=org_chat.post(db,f.team.now,dict(group_id=room,revision=3,
                body="Delegated request.",mentions=["coordinator"]),actor=f.member,
                question=dict(event=root))["event_id"]
            links=self.seed(db,f,room,1000,sender="coordinator")
            db.execute("""UPDATE org_chat_routes SET question=%s
                WHERE member=%s AND event BETWEEN %s AND %s""",(intermediate,f.member,links[0],links[-1]))
            org_chat.post(db,f.team.now,dict(group_id=room,revision=3,
                body="Updated root request.",supersedes=root),actor="owner",passive=True)
            visible=self.seed(db,f,room,22)
            db.execute("ANALYZE org_chat_routes")
            db.execute("ANALYZE org_events")
            db.execute("ANALYZE org_chat_log")
        for size in (1,20):
            self.assertEqual([v["id"] for v in self.incoming(f,root-1,size+1)],visible[:size+1])
            signed("transitive",root-1,size)

        # Reuse the real transitive dependency after a fresh cursor. A handful
        # of rejected candidates must not trigger a full scan of valid backlog.
        with f.team.db() as db:
            short=self.seed(db,f,room,6,sender="coordinator")
            db.execute("""UPDATE org_chat_routes SET question=%s
                WHERE member=%s AND event BETWEEN %s AND %s""",(intermediate,f.member,short[0],short[-1]))
            dense=self.seed(db,f,room,10000)
            db.execute("ANALYZE org_chat_routes")
            db.execute("ANALYZE org_events")
            db.execute("ANALYZE org_chat_log")
        for skipped in (1,2,6):
            after=short[-1]-skipped
            for size in (1,20):
                self.assertEqual([v["id"] for v in self.incoming(f,after,size+1)],dense[:size+1])
                signed("mixed-"+str(skipped),after,size)
