"""Offline current file recall source trace; no product source changes."""
from unittest.mock import patch
from studio import agent_arrival as wire, agent_arrival_mail as mail, agent_memory, agent_memory_mail, agent_messages, agent_models, agent_shared_files
from tests.borrowed_fixture import setup_fixture
from tests.test_agent_worker_mail import IndependentMail
from tests.test_agent_shared_file_worker import SharedWorker
from tests.test_agent_shared_documents import ORIGIN
from studio.agent import Agent

class Diagnostic(SharedWorker):
    def trace(self):
        flags=[]
        prepare=agent_memory_mail.prepare
        stage=agent_memory.stage
        recheck=agent_memory_mail.recheck
        def prepare_wrap(*a,**kw):
            frame=prepare(*a,**kw)
            flags.append(("prepare", bool(frame), bool(frame and frame.check), bool(frame and frame.source), bool(frame and frame.draft_context)))
            return frame
        def stage_wrap(db,request,frame,draft,**kw):
            flags.append(("stage-input",bool(frame),bool(frame and frame.check),bool(frame and frame.source),bool(frame and frame.draft_context)))
            result=stage(db,request,frame,draft,**kw)
            pending=agent_memory.pending(db,request)
            flags.append(("stage-output",bool(pending),bool(pending and pending.get("check")),bool(pending and pending.get("context_only"))))
            return result
        def check_wrap(*a,**kw):
            result=recheck(*a,**kw)
            flags.append(("recheck",tuple(sorted(result))))
            return result
        self.enterContext(patch.object(agent_memory_mail,"prepare",side_effect=prepare_wrap))
        self.enterContext(patch.object(agent_memory,"stage",side_effect=stage_wrap))
        self.enterContext(patch.object(agent_memory_mail,"recheck",side_effect=check_wrap))
        return flags

    def test_plain_memory_on_actual_signed_proof(self):
        flags=self.trace()
        f=setup_fixture(self,IndependentMail())
        send=f.place(ORIGIN); f.private_model()
        note=f.a.remember("Private synthetic core.")
        f.a.memory(enabled=True,core=[note])
        event=f.owner(body="Current ordinary question.")["event_id"]
        with patch.object(agent_models,"complete",return_value=(agent_models.NativeTurn("Current ordinary answer."),(30,8))) as model:
            self.assertEqual(mail.idle(f.a,send,mail_tools=True),"completed")
            model.assert_called_once()
        sent,=[r["data"] for r in f.p.sent if r["action"]=="deliver"]
        self.assertEqual(sent["event"],event)
        print("RECALL_TRACE plain",flags,"outbound",sorted(sent),flush=True)

    def test_selected_file_memory_on_trace(self):
        flags=self.trace()
        try:
            self._roundtrip(memory=True)
        except KeyError as err:
            self.assertEqual(err.args,("recall",))
            self.assertTrue(any(g[0]=="recheck" for g in flags))
            # R7 original fixture already verifies actual ready/completed and
            # two model calls before reaching this exact final assertion.
            print("RECALL_TRACE file original-proposed-proof-absent",flags,flush=True)
        else:
            print("RECALL_TRACE file original-proposed-proof-present",flags,flush=True)

    def test_exact_valid_signed_recall_and_selected_file_accepts(self):
        f=setup_fixture(self,IndependentMail())
        send=f.place(ORIGIN); f.private_model()
        wire.call(f.a,"status",{},send)
        prior=f.owner(body="Earlier exact source.")["event_id"]
        first,=agent_messages.poll(f.a,send)["result"]["messages"]
        agent_messages.deliver(f.a,prior,"Earlier response.",send,source=first["source"])
        event=f.owner(body="Current question, attach the selected file.")["event_id"]
        msg=next(q for q in agent_messages.poll(f.a,send)["result"]["messages"] if q["id"]==event)
        select=dict(event=event,source=msg["source"],recall=[prior,event])
        proof=wire.call(f.a,"poll",select,send)["result"]
        self.assertEqual({item["id"] for item in proof["items"]},{prior,event})
        key=agent_shared_files.Client(f.a,send).upload("Output.txt","text/plain",b"Exact selected local bytes")
        reply=wire.call(f.a,"deliver",dict(select,recall_check=proof["check"],body="See selected file.",files=[key]),send)["result"]
        self.assertEqual(reply["state"],"delivered")
        with f.p.db() as db:
            self.assertEqual(db.execute("SELECT event_id FROM studio_media WHERE id=%s",(key,)).fetchone()[0],reply["event"])
        print("RECALL_TRACE signed-valid",event,reply["event"],"bound",flush=True)
