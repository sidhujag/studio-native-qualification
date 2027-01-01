"""Existing exact long natural reply disposition; offline model transport only."""
from unittest import TestCase
from unittest.mock import patch
from studio import agent_arrival_mail as mail, agent_models
from tests.borrowed_fixture import setup_fixture
from tests.test_agent_worker_mail import IndependentMail
from tests.test_agent_shared_documents import ORIGIN

LONG=("Detailed current synthetic result. "*46)+"END_OF_COMPLETE_AUTHORED_REPLY"
SHORT="A short current answer."

class Overflow(TestCase):
    def run_mode(self,*,structured,body):
        f=setup_fixture(self,IndependentMail())
        send=f.place(ORIGIN)
        f.private_model()
        event=f.owner(body="Provide the actual complete result.")["event_id"]
        seen=[]
        def complete(route,prompt,**kw):
            seen.append(bool(kw.get("functions")))
            return agent_models.NativeTurn(body),(30,400 if body==LONG else 8)
        with patch.object(agent_models,"complete",side_effect=complete) as model:
            result=mail.run_one(f.a,send,automatic=True,mail_tools=structured)
            model.assert_called_once()
        with f.a.store() as db:
            row,=list(db.execute("SELECT state,reason,text,inputs,outputs FROM agent_model_runs"))
            goals=[dict(g) for g in db.execute("SELECT state,result FROM goals")]
        sent=[r["data"] for r in f.p.sent if r["action"]=="deliver"]
        print("OVERFLOW_TRACE",structured,len(body),result["state"],row["state"],len(row["text"]),row["inputs"],row["outputs"],"goals",[(g["state"],len(g["result"] or "")) for g in goals],"outbound",len(sent),"functions",seen,flush=True)
        return event,result,row,goals,sent

    def test_structured_long_completed_provider_reply_currently_lost(self):
        self.assertGreater(len(LONG),1200)
        event,result,row,goals,sent=self.run_mode(structured=True,body=LONG)
        self.assertEqual(result["state"],"failed")
        self.assertEqual((row["state"],row["reason"],row["text"]),("failed","No usable model answer. Check the receipt.",""))
        self.assertEqual((row["inputs"],row["outputs"]),(30,400))
        self.assertEqual(sent,[])

    def test_plain_long_completed_provider_reply_currently_held(self):
        event,result,row,goals,sent=self.run_mode(structured=False,body=LONG)
        self.assertEqual(result["state"],"held")
        self.assertEqual((row["state"],row["text"]),("completed",LONG))
        self.assertEqual((row["inputs"],row["outputs"]),(30,400))
        self.assertTrue(any(g["state"]=="completed" and g["result"]==LONG for g in goals))
        self.assertEqual(sent,[])

    def test_short_current_signed_native_text_both_modes(self):
        for structured in (False,True):
            with self.subTest(structured=structured):
                event,result,row,goals,sent=self.run_mode(structured=structured,body=SHORT)
                self.assertEqual(result["state"],"delivered")
                self.assertEqual((row["state"],row["text"]),("completed",SHORT))
                self.assertEqual(len(sent),1)
                self.assertEqual(sent[0]["event"],event)
                self.assertEqual(sent[0]["body"],SHORT)
                self.assertNotIn("files",sent[0])
