"""Read-only diagnostic runner for two exact V18 synthetic test witnesses.
No product source patches. Both original test methods and deadlines run unchanged.
"""
import argparse, asyncio, contextlib, inspect, json, os, pathlib, subprocess, sys, unittest
import psycopg
from psycopg.conninfo import conninfo_to_dict
from unittest.mock import patch
sys.path.insert(0,os.getcwd())
p=argparse.ArgumentParser()
p.add_argument("--partition",required=True,choices=["2","rtc"])
p.add_argument("--shards")
p.add_argument("--timeout")
p.add_argument("--expected",required=True)
p.add_argument("--output",required=True)
a=p.parse_args()
m=json.loads(pathlib.Path(a.expected).read_text())
def git(*args):return subprocess.check_output(["git",*args],text=True).strip()
assert (git("rev-parse","HEAD"),git("rev-parse","HEAD^{tree}"))==(m["head"],m["tree"])==("b158679fd9fec2201a4fb431bfe5e57616a2c6ce","5f8cd0798f14784260f9492a9cb8494ae54baa20")
assert not git("status","--porcelain")
dsn=os.environ["STUDIO_TEST_PG_URL"]
d=conninfo_to_dict(dsn)
assert d["host"]=="127.0.0.1" and d["user"]=="studio_app" and d["dbname"]=="studio_fixture"
with psycopg.connect(dsn) as db:
    assert db.execute("SELECT current_setting('server_version_num')::int,current_user").fetchone()==(190000,"studio_app")
    assert db.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()==("1.0.0",)
print("DIAG_PIN",m["head"],m["tree"],flush=True)
variant="VARIANT_CHOICE"
stats="STATS_CHOICE"
assert variant in ("base","candidate") and stats in ("normal","analyzed")
import hashlib, importlib
path=pathlib.Path("studio/org_voice_recall.py")
original_source=path.read_bytes()
candidate="\"\"\"Reopen only an active member's own finalized speech from hosted calls.\"\"\"\n\nfrom . import org_readers, org_spoken, org_store\n\n_LIMIT = 64\n\n\ndef _read(db, member_id, now, ids=None, *, own_notes=None, question=None):\n    if not org_spoken.installed(db):\n        return []\n    member=db.execute(\"\"\"SELECT id IN (SELECT member_id FROM org_reading),sector FROM org_members\n                         WHERE id=%s AND active=1 AND EXISTS\n                         (SELECT 1 FROM org_calls WHERE actor=org_members.id)\"\"\", (member_id,)).fetchone()\n    if not member:\n        return []\n    from . import org_lineage\n    # Each fragment is a personal note. Walk its existing scope index newest\n    # first, or start at the exact original note IDs when rechecking excerpts.\n    source=\"org_notes n\"\n    args=()\n    if ids is not None:\n        source=\"\"\"jsonb_array_elements_text(%s::jsonb) refs(value)\n            CROSS JOIN LATERAL (SELECT * FROM org_notes WHERE id=refs.value::bigint LIMIT 1) n\"\"\"\n        args=(org_store.compact(sorted(org_spoken.sources(db,ids))),)\n    # Page at the question before limiting the window. Keep today's\n    # withdrawals, lineage and speaker checks even on an older page.\n    # Meet captions can arrive after the DM despite starting earlier.\n    # The acknowledged cursor resolves ties, never an earlier second.\n    through = min(now, question[\"at\"]) if question else now\n    before = question[\"id\"] if question else None\n    # Every eligible note has at most one spoken row and one call.\n    # Keep all fragments tied at the timestamp boundary before applying\n    # the exact existing call/start/id ordering.\n    fragments=list(db.execute(f\"\"\"SELECT id,created_at,channel,speaker,body,call_id,after_event\n        FROM (SELECT n.id,n.created_at,c.channel,s.speaker,n.body,c.id AS call_id,s.after_event,s.start_ms\n        FROM {source}\n        CROSS JOIN LATERAL (SELECT * FROM org_spoken WHERE note=n.id LIMIT 1) s\n        CROSS JOIN LATERAL (SELECT * FROM org_calls WHERE id=s.call LIMIT 1) c\n        WHERE n.sector=%s AND n.member_id=%s AND n.group_id='' AND c.actor=%s\n          AND s.speaker!='draft' AND n.withdrawn_at IS NULL AND n.superseded_by IS NULL AND n.created_at<=%s\n          AND (%s::bigint IS NULL OR s.after_event<%s OR (c.channel='Meet' AND n.created_at<%s))\n          AND {org_spoken.REPLY_WINDOW}\n        ORDER BY n.created_at DESC FETCH FIRST %s ROWS WITH TIES) recent\n        ORDER BY created_at DESC,call_id DESC,start_ms DESC,id DESC LIMIT %s\"\"\",\n        (*args,member[1],member_id,member_id,through,before,before,through,own_notes,own_notes,_LIMIT,_LIMIT)))\n    hidden=org_lineage.Inputs().filter(db,now,\"note\",[row[0] for row in fragments])\n    names=org_spoken.display_names(db,[r[0] for r in fragments if r[2]==\"Meet\" and r[3]==\"user\"])\n    bodies=org_spoken.compose(db,{r[0]:r[4] for r in fragments\n                                  if r[0] not in hidden and (not member[0] or org_readers._neutral(r[4]))})\n    views=org_spoken.excerpts(db,bodies,names)\n    return [dict(id=key,at=min(now,at+elapsed),via=via,sender=(\"you\" if role==\"assistant\" else\n                 \"participant\" if via==\"Meet\" else \"owner\"),text=text,room_id=call,note=key,after_event=after,\n                 **({\"sender_name\":name} if name else {}))\n            for key,at,via,role,body,call,after in fragments\n            for text,name,elapsed in reversed(views.get(key,()))\n            if not member[0] or org_readers._neutral(text)]\n\n\ndef rows(db, member_id, now, *, own_notes=None, question=None):\n    \"\"\"Return recent attributable lines for the shared conversation ranker.\"\"\"\n    return _read(db, member_id, now, own_notes=own_notes, question=question)[:_LIMIT]\n\n\ndef current(db, member_id, items, now):\n    \"\"\"New activity can move the window. Recheck the exact original excerpts.\"\"\"\n    if not items:\n        return True\n    if len(items)>_LIMIT or any(type(item.get(\"id\")) is not int for item in items):\n        return False\n    visible = _read(db, member_id, now, [item[\"id\"] for item in items])\n    return all(item in visible for item in items)\n".encode()
if variant=="candidate":
    assert "studio.org_voice_recall" not in sys.modules
    path.write_bytes(candidate)
    try:
        importlib.import_module("studio.org_voice_recall")
    finally:
        path.write_bytes(original_source)
print("DIAG_VARIANT",variant,stats,hashlib.sha256(original_source).hexdigest(),hashlib.sha256(candidate if variant=="candidate" else original_source).hexdigest(),flush=True)
assert not git("status","--porcelain")

if a.partition=="2":
    import tests.test_org_voice_window as fixture
    original=fixture.measure_reads
    @contextlib.contextmanager
    def observed():
        with original() as work:
            yield work
        print("DIAG_PLAN "+json.dumps(dict(blocks=work.blocks,statements=work.statements,plans=work.plans),default=str,separators=(",",":")),flush=True)
    with patch.object(fixture,"measure_reads",observed):
        if stats=="analyzed":
            # Explicitly refresh real planner statistics on the existing
            # synthetic fixture before each cost snapshot. Original test
            # assertions and all product data remain unchanged.
            original_db=fixture.store.database
            original_test=fixture.VoiceWindow.test_read_only_window_and_exact_validation_use_personal_index
            def analyzed(self):
                @contextlib.contextmanager
                def db(path,*args,**kwargs):
                    if path==self.path and not kwargs.get("write",False):
                        with original_db(path,write=True) as writer:
                            for table in ("org_notes","org_spoken","org_calls"):
                                writer.execute("ANALYZE "+table)
                    with original_db(path,*args,**kwargs) as cn:
                        yield cn
                with patch.object(fixture.store,"database",db):
                    return original_test(self)
            with patch.object(fixture.VoiceWindow,"test_read_only_window_and_exact_validation_use_personal_index",analyzed):
                suite=unittest.defaultTestLoader.loadTestsFromName("tests.test_org_voice_window")
                result=unittest.TextTestRunner(verbosity=2).run(suite)
        else:
            suite=unittest.defaultTestLoader.loadTestsFromName("tests.test_org_voice_window")
            result=unittest.TextTestRunner(verbosity=2).run(suite)
else:
    import tests.test_agent_anam_transport as fixture
    original=fixture.until
    def task_state(task):
        if not isinstance(task,asyncio.Task):return None
        return dict(done=task.done(),cancelled=task.cancelled(),exception=type(task.exception()).__name__ if task.done() and not task.cancelled() and task.exception() else None,
                    stack=[(f.f_code.co_name,f.f_lineno) for f in task.get_stack(limit=8)])
    async def observed(predicate,*args,**kwargs):
        try:
            return await original(predicate,*args,**kwargs)
        except TimeoutError:
            nonlocals=inspect.getclosurevars(predicate).nonlocals
            f=nonlocals.get("self")
            if f is not None:
                live=getattr(f,"live",None)
                print("DIAG_RTC "+json.dumps(dict(requests=len(getattr(f,"requests",[])),changed=nonlocals.get("changed"),snapshots=len(nonlocals.get("snapshots",[])),
                    turn=getattr(live,"turn",None),reply=task_state(getattr(live,"reply",None)),pump=task_state(getattr(f,"pump",None)),calls=list(getattr(live,"calls",{}) or {}),
                    tasks=[dict(name=t.get_name(),state=task_state(t)) for t in asyncio.all_tasks()]),default=str,separators=(",",":")),flush=True)
            raise
    with patch.object(fixture,"until",observed):
        names=["tests.test_agent_anam_transport."+k+".test_joint_renderer_context_and_recall_withdrawn_during_observer" for k in ("SignedMedia","PostgresSignedUtterance")]
        suite=unittest.defaultTestLoader.loadTestsFromName("tests.test_agent_anam_transport")
        result=unittest.TextTestRunner(verbosity=2).run(suite)
assert not git("status","--porcelain")
assert result.testsRun==(4 if a.partition=="2" else 27) and not result.skipped
raise SystemExit(0 if result.wasSuccessful() else 1)
