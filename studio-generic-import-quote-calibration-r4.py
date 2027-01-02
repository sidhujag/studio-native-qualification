"""Synthetic current calibrated signed file result only; no provider calls."""
from unittest import TestCase
from tests.test_agent_semantic import SemanticFiles
import os

class QuoteCalibration(TestCase):
    def trial(self,cap,changed=False):
        case=SemanticFiles("test_signed_tight_file_reply")
        case.setUp()
        original=case.grant
        def grant(**kwargs):
            if kwargs.get("budget_micros")==25660:
                kwargs["budget_micros"]=cap
            return original(**kwargs)
        case.grant=grant
        success=False
        error=""
        try:
            case._file_reply(signed=True,changed=changed)
            success=True
        except AssertionError as exc:
            error=str(exc).splitlines()[0][:140]
        except KeyError as exc:
            if exc.args!=("text_omitted",):
                raise
            error="Full selected result fits; original tight compact oracle not exercised."
        finally:
            with case.a.store() as db:
                rows=[tuple(r) for r in db.execute("SELECT kind,state,reserve,cost,inputs,outputs,reason FROM agent_model_runs ORDER BY rowid")]
            print("IMPORT_QUOTE",cap,int(changed),int(success),len(case.posts),repr(rows),error,flush=True)
            case.doCleanups()
        return success

    def test_signed_tight_quote_window(self):
        baseline=os.environ["IMPORT_QUOTE_LANE"]=="baseline"
        self.assertEqual(self.trial(25660),baseline)
        if baseline:
            self.assertTrue(self.trial(25660,changed=True))
            return
        self.assertFalse(self.trial(25661))
        minimal=next((cap for cap in range(25662,25676) if self.trial(cap)),None)
        self.assertIsNotNone(minimal,"No nearby quote preserved the original compact-result assertions.")
        self.assertFalse(self.trial(minimal-1))
        self.assertTrue(self.trial(minimal,changed=True))
        print("IMPORT_QUOTE_MINIMUM",minimal,flush=True)
