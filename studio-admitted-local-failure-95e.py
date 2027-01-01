"""Qualification-only one-brain comparison, isolated local PG/SQLite; no live provider."""
import json
import os
from unittest import TestCase
from unittest.mock import patch

from studio import agent_arrival as wire, agent_context, agent_inference as ai, agent_local
from studio import agent_models, agent_notepad, agent_recall, agent_reminders, org_appearance, org_voice_access
from studio.agent import Agent
from tests.borrowed_fixture import setup_fixture
from tests.test_agent_reminders import Reminders
from tests.test_agent_live import Live

REASON = "Fictional orchid deadline already passed"
STALE = "Fictional stale pad replacement"
NEWER = "Fictional newer pad objective"
CANDIDATE = os.environ["LANE"].startswith("candidate")


def outcome_rows(agent):
    with agent.store() as db:
        return [r for r,_ in agent_recall.recent_work(db,agent,authored=True,limit=12)
                if r.get("source_kind")=="tool_result" and r.get("tool") in ("schedule_reminder","write_notepad")]


class AdmittedFailure(TestCase):
    def test_ordinary(self):
        f=setup_fixture(self,Reminders())
        f.approve()
        f.a.memory(enabled=True)
        now=1800000000
        with patch.object(agent_local,"now",return_value=now):
            goal=f.a.goal("Consider a local deadline")
            f.provider.return_value=agent_models.NativeTurn("",f.call(now-1,REASON)),(30,8)
            first=f.a.run(goal=goal,steps=1)
            self.assertEqual(first["state"],"ready")
            self.assertFalse(f.pending())
            f.provider.return_value=f.response("answer","The deadline was already past.")
            result=Agent(f.path).run(goal=goal,steps=1)
            self.assertEqual(result["text"],"The deadline was already past.")
            packet=json.loads(f.provider.call_args.args[1])
            self.assertEqual(packet["previous_local_results"],dict(schedule_reminder=dict(ok=False)))
        cold=Agent(f.path)
        row,=outcome_rows(cold)
        self.assertEqual((row["source_context"],row["ok"],row["audience"]),("work",False,"agent_private"))
        self.assertNotIn(REASON,str(row))
        with cold.store() as db:
            exact,=agent_recall.model_page(db,cold,dict(query="",cursor="",open=[row["id"]]))["items"]
            self.assertEqual((exact["id"],exact["source_context"],exact["ok"]),(row["id"],"work",False))
            recent,_=agent_context.recent(db,cold,("work",))
            self.assertIn(row["id"],[r["id"] for r in recent])
            self.assertNotIn(REASON,json.dumps(ai.export_state(db,cold.actor)))
        self.assertEqual(f.provider.call_count,2)
        print("ADMITTED_FAILURE",json.dumps(dict(source="work",returned_error=True,scheduled=False,
                    cold_outcomes=[dict(ok=row["ok"],source=row["source_context"])],provider_calls=2)),flush=True)

    def live_case(self,channel):
        f=setup_fixture(self,Live())
        agent=f.agent
        route="llama:local-reminder"
        with agent.store(write=True) as db:
            ai.grant(db,agent.actor,route=route,private=True,payer="own",calls=12)
        agent.continuation(dict(route=route,effort="low",steps=3,budget_micros=0))
        agent.memory(enabled=True)
        original=f.open(channel)
        # Same signed operator call receipt binding as Live.outside, with exact
        # original channel. This fixture exercises local admission/observer, not
        # external Calendar invitation issuance or provider media delivery.
        member=wire.receipt(agent)["member"]
        with f.f.db() as db:
            pin=org_voice_access.require(db,member,"test-build",meeting=channel=="Meet")
            call,=db.execute("""INSERT INTO org_calls(ticket,actor,channel,sector,start,expires,status,revision,
                                   remote,deployment,live_seconds) VALUES(%s,%s,%s,'ops',%s,%s,'live',1,
                                   'session_confirmed','test-build',0) RETURNING id""",
                              (original.ticket,member,channel,f.now,f.now+1800)).fetchone()
            org_voice_access.bind(db,call,pin,operator=True)
            org_appearance.bind_call(db,call,member)
        with patch.object(wire,"https",return_value=f.f.send):
            self.assertTrue(original.current())
            self.assertTrue(original.observer_current())
            self.assertIn("schedule_reminder",{t["name"] for t in original.reminder_tools()})
            with agent.store() as db:
                self.assertIsNotNone(agent_reminders.approval(db,agent.actor))
                request,=db.execute("SELECT request FROM agent_live_calls WHERE ticket=?",(original.ticket,)).fetchone()
            returned=original.local_reminder("schedule_reminder","expired",json.dumps(dict(at=f.now-1,reason=REASON)))
            self.assertEqual(returned,{"result":{"error":"Local reminder is unavailable or no longer pending."}})
            self.assertTrue(original.current()); self.assertTrue(original.observer_current())
            self.assertEqual(original.local_reminder("schedule_reminder","expired",
                json.dumps(dict(at=f.now-1,reason=REASON))),returned)
            cold=Agent(agent.path)
            source="meet" if channel=="Meet" else "private_call"
            with cold.store() as db:
                self.assertFalse(agent_reminders.pending(db))
                self.assertNotIn(REASON,json.dumps(ai.export_state(db,cold.actor)))
            # Existing note CAS: the call has not seen this newer actor edit.
            # A stale, nonsecret replacement must not overwrite it.
            self.assertTrue(original.context_access())
            with agent.store(write=True) as db:
                agent_notepad.write(db,agent.actor,dict(text=NEWER),now=f.now)
            stale=original.local_notepad("stale-note",json.dumps(dict(text=STALE)))
            self.assertEqual(stale,{"result":{"error":"The working note changed. Read it again before editing."}})
            self.assertEqual(original.local_notepad("stale-note",json.dumps(dict(text=STALE))),stale)
            self.assertTrue(original.current());self.assertTrue(original.observer_current())
            rows=outcome_rows(cold)
            expected={"schedule_reminder","write_notepad"} if CANDIDATE else set()
            self.assertEqual({r["tool"] for r in rows},expected)
            self.assertEqual(len(rows),len(expected))
            self.assertTrue(all(r["ok"] is False and r["source_context"]==source and
                                r["audience"]=="agent_private" for r in rows))
            with cold.store() as db:
                self.assertEqual(db.execute("SELECT text FROM memories WHERE id=?",(agent_notepad.ID,)).fetchone()[0],NEWER)
                self.assertFalse(agent_reminders.pending(db))
                for i,name in enumerate(("schedule_reminder","write_notepad")):
                    ident="effect:"+request+":"+str(i)
                    items=agent_recall.model_page(db,cold,dict(query="",cursor="",open=[ident]))["items"]
                    if CANDIDATE:
                        item,=items
                        self.assertEqual((item["id"],item["tool"],item["source_context"],item["ok"]),
                                         (ident,name,source,False))
                        self.assertNotIn(REASON,str(item));self.assertNotIn(STALE,str(item))
                    else:
                        self.assertFalse(items)
                recent,_=agent_context.recent(db,cold,("work",))
                ids={r["id"] for r in recent}
                self.assertEqual(ids.intersection({"effect:"+request+":0","effect:"+request+":1"}),
                    {"effect:"+request+":0","effect:"+request+":1"} if CANDIDATE else set())
                portable=json.dumps(ai.export_state(db,cold.actor))
                self.assertNotIn(REASON,portable);self.assertNotIn(STALE,portable)
            # Same admitted call and identical offered name succeeds for a
            # future timestamp; prove absence above was not a broken store/reader.
            valid=original.local_reminder("schedule_reminder","future",json.dumps(dict(at=f.now+60,reason="Positive control")))
            self.assertEqual(valid["result"]["at"],f.now+60)
            all_rows=outcome_rows(Agent(agent.path))
            control,=[r for r in all_rows if r["ok"] is True]
            self.assertEqual(len(all_rows),1+len(expected))
            self.assertEqual((control["source_context"],control["ok"],control["audience"]),(source,True,"agent_private"))
            self.assertEqual(control["id"],"effect:"+request+(":2" if CANDIDATE else ":0"))
            with cold.store() as db:
                self.assertEqual(len(agent_reminders.pending(db)),1)
                exact,=agent_recall.model_page(db,cold,dict(query="",cursor="",open=[control["id"]]))["items"]
                self.assertEqual((exact["id"],exact["source_context"],exact["ok"]),(control["id"],source,True))
                recent,_=agent_context.recent(db,cold,("work",))
                self.assertIn(control["id"],[r["id"] for r in recent])
                self.assertNotIn(REASON,json.dumps(ai.export_state(db,cold.actor)))
            # Current observer control: original receipt no longer admits tools.
            with f.f.db() as db:
                db.execute("UPDATE org_calls SET status='ended' WHERE ticket=%s",(original.ticket,))
            self.assertFalse(original.observer_current())
            self.assertIsNone(original.local_reminder("schedule_reminder","denied",json.dumps(dict(at=f.now+120,reason="Not admitted"))))
            self.assertEqual(outcome_rows(Agent(agent.path)),all_rows)
        print("ADMITTED_FAILURE",json.dumps(dict(source=source,returned_error=True,scheduled=False,
                    cold_outcomes=sorted(expected),stale_note_unchanged=True,positive_control=True,revoked_observer_retained=False)),flush=True)

    def test_private_live(self):
        self.live_case("Studio call")

    def test_meet_live(self):
        self.live_case("Meet")
