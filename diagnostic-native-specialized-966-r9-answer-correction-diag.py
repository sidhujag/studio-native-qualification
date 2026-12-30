from studio import agent_mail_archive as ar, agent_recall, agent_memory as mem
import json
_f=ar._finish_words
def _fw(db,scope,reply,text,proposal):
    link=proposal.get("own_reply",{})
    row=db.execute("SELECT payload FROM arrival_observations WHERE workspace=? AND reference=? AND member=? AND event=?",(*scope,reply)).fetchone()
    body=json.loads(row[0]) if row and row[0] else None
    print("ALIAS_DIAG pre",reply,"text",repr(text),"alias",link,"retired",proposal.get("own_retired"),"words",repr(ar.reply_words(db,agent_recall._actor(db),link)),"payload",repr(body),flush=True)
    result=_f(db,scope,reply,text,proposal)
    print("ALIAS_DIAG post",reply,"retired",result[1].get("own_retired"),flush=True)
    return result
ar._finish_words=_fw
_ret=mem._retire_contexts
def _retire(db,keys,**kw):
    print("RETIRE_DIAG keys",str(keys),"kwargs",kw,flush=True)
    result=_ret(db,keys,**kw)
    print("RETIRE_DIAG result",result,"rows",[(row[0],row[1]) for row in db.execute("SELECT request_id,json_extract(proposed,'$.own_retired') FROM agent_model_runs WHERE proposed IS NOT NULL")] if db.execute("SELECT 1 FROM sqlite_master WHERE name='agent_model_runs'").fetchone() else [],flush=True)
    return result
mem._retire_contexts=_retire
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
