# Isolated synthetic diagnostic only. Run with python -B from exact R8/R9 checkout.
import unittest
import json
from studio import agent_memory as m, agent_recall as r
from tests.test_agent_answer_correction import Text

_old_candidate=m.Context.candidate
_old_remember=m._remember
def candidate(self,db,draft):
    got=_old_candidate(self,db,draft)
    if isinstance(draft,dict) and draft.get("insight")=="Use fourteen fields.":
        print("CORRECTION_DIAG candidate", repr(got), "current", self.current(db),
              "scope", self.scope, "event",self.event, "source",self.source,
              "cards",repr([(c.get("key"),c["origins"]) for c in self.cards]),
              "recent pins",repr(self.recent_pins),flush=True)
    return got
def remember(db,key,scope,draft,now):
    relevant=isinstance(draft,dict) and (draft.get("insight")=="Use fourteen fields." or draft.get("topic")=="Observed conversation")
    if relevant:
        print("CORRECTION_DIAG remember",key,scope,repr(draft),flush=True)
        if "origins" in draft:
            origins=draft["origins"]
            print("CORRECTION_DIAG valid",m._valid(db,origins),
                  "lineage",repr(m._learned_lineage(db,draft,{})),
                  "hidden",repr(m._retired_reflections(db)),flush=True)
            for ident,pin in origins.get("local_records",{}).items():
                print("CORRECTION_DIAG record",ident,pin,r.record_pin(db,ident,current_work=True),flush=True)
            for kind,values in origins.items():
                one={kind:values}
                if kind!="direct_observations":
                    print("CORRECTION_DIAG valid partial",kind,m._valid(db,one),flush=True)
    got=_old_remember(db,key,scope,draft,now)
    if relevant:
        print("CORRECTION_DIAG remembered",got,db.execute("SELECT topic,insight FROM agent_insights WHERE id=?",(key,)).fetchone(),flush=True)
    return got
m.Context.candidate=candidate
m._remember=remember

class Diagnose(Text):
    def test_exact(self):
        try:
            super().test_late_edit_reopens_the_corrected_experience_once()
        finally:
            with self.f.a.store() as db:
                for row in db.execute("SELECT request_id,text,proposed FROM agent_model_runs ORDER BY rowid"):
                    print("CORRECTION_DIAG model",dict(row),flush=True)
                for row in db.execute("SELECT id,topic,insight,origins,parents FROM agent_insights"):
                    print("CORRECTION_DIAG final insight",dict(row),m._valid(db,json.loads(row["origins"])),flush=True)

suite=unittest.TestSuite([Diagnose("test_exact")])
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
