

class QualificationLateMailAttribution(TestCase):
    def test_current_late_report_exact_cost_and_attribution_scan(self):
        import sqlite3
        from time import perf_counter_ns
        for size in (10,100,1000):
            db=sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            db.row_factory=sqlite3.Row
            ai.install(db)
            def save(request, proposed=None, actor="worker", objective="task", cost=1):
                db.execute("""INSERT INTO agent_model_runs(actor,objective,request_id,usage_ref,
                    scope,kind,state,cost,proposed) VALUES(?,?,?,?,'private','ordinary','completed',?,?)""",
                    (actor,objective,request,request,cost,proposed))
            def turn(i,actor="worker",objective="task"):
                stamp=agent_store.digest([actor,objective,i])
                request="mail-answer:"+stamp
                save("mail-choose:"+stamp,actor=actor,objective=objective,cost=7 if i==0 and actor=="worker" and objective=="task" else 1)
                save(request,agent_store.encode(dict(operation="action-"+agent_store.digest(request))),actor,objective,cost=11 if i==0 and actor=="worker" and objective=="task" else 1)
                return stamp,request
            stamp,request=turn(0)
            for i in range(1,size+1):
                turn(i)
            # Cross-actor and cross-objective records may not enter attribution.
            for i in range(4):
                turn(i,"other","task")
                turn(i,"worker","unrelated")
            report="mail-result-"+agent_store.digest(request)
            save(report,cost=13)
            seq,=db.execute("SELECT rowid FROM agent_model_runs WHERE request_id=?",(report,)).fetchone()
            db.commit()
            for analyzed in (False,True):
                if analyzed:
                    db.execute("ANALYZE")
                progress=[0]
                def tick():
                    progress[0]+=1
                    return 0
                digest=agent_store.digest
                with patch.object(agent_outcomes,"_SAMPLE_LIMIT",1):
                    db.set_progress_handler(tick,1)
                    try:
                        with patch.object(agent_store,"digest",wraps=digest) as observed:
                            start=perf_counter_ns()
                            reports=agent_outcomes._mail_reports(db,"worker","task")
                            elapsed=perf_counter_ns()-start
                    finally:
                        db.set_progress_handler(None,0)
                    self.assertEqual(reports,{seq:"turn:"+stamp})
                    self.assertEqual(observed.call_count,size+1)
                    turns=list(agent_outcomes.attempts(db,"worker","task"))
                    self.assertEqual(len(turns),1)
                    key,attempt=turns[0]
                    self.assertEqual(key[2],"answer")
                    self.assertEqual([cost[0] for cost in attempt.costs],[7,11,13])
                    self.assertEqual(len(attempt.costs),3)
                    self.assertTrue(attempt.delivered)
                    print("MAIL_REPORT_SCAN",dict(intervening=size,analyzed=analyzed,vm_ops=progress[0],
                        digests=observed.call_count,elapsed_instrumented_ns=elapsed,charges=len(attempt.costs)),flush=True)
