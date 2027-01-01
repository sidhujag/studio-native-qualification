"""Exact cold decision-enabled retirement comparison. Synthetic signed native fixture only."""
import json
from unittest import TestCase
from unittest.mock import patch

from studio import agent_iterative, agent_local
from tests.borrowed_fixture import setup_fixture
from tests.test_agent_assignment import Assigned


class ColdDecisionRecovery(TestCase):
    def start(self):
        f=setup_fixture(self,Assigned())
        f.prepare();f.tools()
        return f,f.start()

    def state(self,f,goal):
        cold=f.w.reopen(0)
        with cold.store() as db:
            return tuple(db.execute("SELECT state,reason,lease,deadline FROM goals WHERE id=?",(goal,)).fetchone())

    def receipts(self,f,goal):
        cold=f.w.reopen(0)
        with cold.store() as db:
            runs=[tuple(r) for r in db.execute("SELECT * FROM agent_model_runs ORDER BY actor,request_id")]
            steps=[tuple(r) for r in db.execute("SELECT * FROM agent_model_steps WHERE goal=? ORDER BY rowid",(goal,))]
            checkpoints=[tuple(r) for r in db.execute("SELECT * FROM checkpoints WHERE goal=? ORDER BY step,phase",(goal,))]
            self.assertTrue(runs and steps and checkpoints)
        return runs,steps,checkpoints

    def retired(self,stopped):
        f,goal=self.start()
        if stopped:
            def retire():
                self.assertEqual(f.status(stop=True)["state"],"stopped")
            reason="The initiative approval was stopped."
        else:
            def retire():
                f.manage(1,"duplicate")
                self.assertEqual(f.wake(),"ready")
                self.assertEqual(f.status()["last"],"stale")
            reason="The original assigned work is no longer active."
        lease,deadline=f.lose_lease_release_transaction(goal,retire)
        start=self.state(f,goal)
        self.assertEqual((start[0],start[2],start[3]),(agent_iterative.READY,lease,deadline))
        before=self.receipts(f,goal)
        calls=f.model.call_count
        self.assertEqual(calls,3)
        with patch.object(agent_local,"now",return_value=deadline-1):
            self.assertEqual(f.w.reopen(0).run(decide=True)["state"],"idle")
            self.assertEqual(self.state(f,goal),start)
        with patch.object(agent_local,"now",return_value=deadline+1):
            for _ in range(2):
                self.assertEqual(f.w.reopen(0).run(decide=True)["state"],"idle")
                self.assertEqual(self.state(f,goal),start)
            decision_after=self.state(f,goal)
            self.assertEqual(self.receipts(f,goal),before)
            self.assertEqual(f.model.call_count,calls)
            # Existing ordinary automatic recovery on the same exact cold
            # receipt; no new signed action or provider request.
            self.assertEqual(f.w.reopen(0).run()["state"],"idle")
            ordinary_after=self.state(f,goal)
            self.assertEqual(ordinary_after,("held",reason,"",0))
            self.assertEqual(self.receipts(f,goal),before)
            f.held_assignment(goal,reason)
        self.assertEqual(f.model.call_count,calls)
        self.assertFalse(any(e["step"]=="submit" for e in f.history()["events"]))
        print("COLD_DECISION_RETIREMENT",json.dumps(dict(kind="stopped" if stopped else "stale",
            before=start[0],decision_after=decision_after[0],decision_lease_retained=bool(decision_after[2]),
            ordinary_after=ordinary_after[0],ordinary_lease_retained=bool(ordinary_after[2]),
            provider_before=calls,provider_after=f.model.call_count,receipts_unchanged=True)),flush=True)

    def test_stopped(self):
        self.retired(True)

    def test_stale(self):
        self.retired(False)

    def test_active(self):
        f,goal=self.start()
        lease,deadline=f.lose_lease_release_transaction(goal,lambda:None)
        start=self.state(f,goal)
        self.assertEqual((start[0],start[2],start[3]),(agent_iterative.READY,lease,deadline))
        before=self.receipts(f,goal)
        calls=f.model.call_count
        self.assertEqual(calls,3)
        with patch.object(agent_local,"now",return_value=deadline-1):
            self.assertEqual(f.w.reopen(0).run(decide=True)["state"],"idle")
            self.assertEqual(self.state(f,goal),start)
        with patch.object(agent_local,"now",return_value=deadline+1):
            self.assertEqual(f.w.reopen(0).run(decide=True)["state"],"idle")
            self.assertEqual(self.state(f,goal),start)
            self.assertEqual(f.w.reopen(0).run()["state"],"idle")
            self.assertEqual(self.state(f,goal),start)
            self.assertEqual(self.receipts(f,goal),before)
            self.assertEqual(f.model.call_count,calls)
            # The original active initiative, not a generic cold wake, can
            # reclaim its own exact pure tool checkpoint.
            self.assertEqual(f.wake(),"ready")
        self.assertEqual(f.model.call_count,calls)
        with f.w.reopen(0).store() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM agent_tool_runs WHERE phase='run'").fetchone()[0],1)
        print("COLD_DECISION_RETIREMENT",json.dumps(dict(kind="active",before=start[0],
            decision_after=start[0],ordinary_after=start[0],provider_before=calls,
            provider_after=f.model.call_count,exact_tool_runs=1,receipts_unchanged_before_reentry=True)),flush=True)
