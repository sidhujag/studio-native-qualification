"""Native paired lineage workload, same exact candidate and same DB snapshot."""
import sys, os, json, pathlib, unittest, time
sys.path.insert(0,str(pathlib.Path.cwd()))
from unittest.mock import patch
from tests.test_org_learning import Learning, studies, store
from tests.native_pg_metrics import measure_reads

class NativeMeasure(Learning):
    def test_native_lineage_reads(self):
        ids=[]
        for n in range(24):
            options=dict(minimum=20,end=self.now+10)
            if ids:
                options.update(baseline_ref=f"study:{ids[-1]}", baseline=dict(numerator=6,denominator=10,cost_micros=1_200_000))
            running=self.call(self.propose(**options),"start")
            self.now+=1
            self.observe(running,source_ref=f"retained owner sample {n}")
            self.now=running["end"]
            studies.tick(self.db,self.now)
            item=self.read(running)
            self.assertEqual(item["status"],"inconclusive")
            self.assertFalse(item["withdrawn"])
            ids.append(item["id"])
            if len(ids) not in (12,24):
                continue
            self.finish_write()
            with store.database(self.path) as db:
                self.assertTrue(db.repeatable_snapshot)
                self.assertEqual(db.execute("SHOW transaction_read_only").fetchone()[0],"on")
                self.assertEqual(db.execute("SHOW server_version_num").fetchone()[0],"190000")
                original=studies._report
                def no_memo(*args,**kwargs):
                    kwargs["lineage"]=None
                    return original(*args,**kwargs)
                for mode in ("view","summary"):
                    def call():
                        if mode=="view": return studies.view(db,self.now)
                        records=[]
                        summary=studies.summary(db,self.now,on_started=records.append)
                        return summary,records
                    with patch.object(studies,"_report",no_memo),measure_reads() as before:
                        old=call()
                    with measure_reads() as after:
                        new=call()
                    self.assertEqual(old,new)
                    self.assertLess(len(after.statements),len(before.statements))
                    self.assertLess(after.blocks,before.blocks)
                    print("PAIR_NATIVE "+json.dumps(dict(studies=len(ids),mode=mode,old_statements=len(before.statements),new_statements=len(after.statements),old_blocks=before.blocks,new_blocks=after.blocks)),flush=True)
            if len(ids)<24:self.start_write()

suite=unittest.TestSuite([NativeMeasure("test_native_lineage_reads")])
r=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not r.wasSuccessful())
