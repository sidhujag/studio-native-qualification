"""Isolated exact-tree native diagnostics, synthetic fixtures only."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
from psycopg.conninfo import conninfo_to_dict
p=argparse.ArgumentParser()
p.add_argument("--partition",required=True,choices=["history","cpu","live"])
p.add_argument("--expected",required=True)
a,_=p.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="4b1a1acb273e09830925d145cddd7b37397b526e"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="f49fd02c88b003a07e7cb07753671a5d401fe233"
assert not git("status","--porcelain")
params=conninfo_to_dict(os.environ["STUDIO_TEST_PG_URL"])
assert params["host"]=="127.0.0.1" and params["dbname"]=="studio_fixture" and params["user"]=="studio_app"
assert sys.version_info[:3]==(3,14,11)
sys.path.insert(0,os.getcwd())
import psycopg
with psycopg.connect(os.environ["STUDIO_TEST_PG_URL"]) as db:
    assert db.info.hostaddr=="127.0.0.1" and db.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]==190000
print("DIAGNOSTIC_EXACT",a.partition,expected["head"],expected["tree"],flush=True)
for e in expected["patches"][a.partition]:
    path=pathlib.Path(e["path"])
    raw=path.read_bytes()
    sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    assert sha==e["preimage"],(path,sha)
    for ch in e["changes"]:
        before,after=map(str.encode,ch[:2]);n=ch[2] if len(ch)>2 else 1
        assert raw.count(before)==n,path
        raw=raw.replace(before,after,n)
    assert hashlib.sha256(raw).hexdigest()==e["posthash"],path
    path.write_bytes(raw);print("DIAGNOSTIC_PATCH",path,sha,e["posthash"],flush=True)
def tests(*names):
    subprocess.run([sys.executable,"-B","-m","unittest","-v",*names],check=True)
if a.partition=="live":
    os.environ["NODE_PATH"]=os.path.join(os.environ["CI_WORK"],"deps","node_modules")
    os.environ["CHROME_PATH"]=subprocess.check_output(["node","-e",'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)'],text=True).strip()
    subprocess.run([os.environ["CHROME_PATH"],"--version"],check=True)
    os.environ["STUDIO_TEST_TEAM_BOARD"]="1"
    tests("tests.test_team_board_live")
elif a.partition=="cpu":
    tests("tests.test_peer_cpu_owner_scale","tests.test_team_board_index","tests.test_peer_hosts","tests.test_arrival_media")
else:
    prefix="tests.test_agent_chat.Channels."
    selected=["test_retired_group_author_preserves_amendment_provenance_and_stamps","test_retired_group_author_preserves_current_recipient_raw_replay","test_retained_byline_is_not_a_contact_or_a_new_reply_target","test_archive_survives_owner_removal_and_roster_retirement","test_replay_receipts_stale_audiences_and_rejoin","test_native_whole_branch_boundary_for_owner_child_and_attachments","test_communication_scope_ignores_retired_roster_history","test_exact_event_stamps_read_one_snapshot_during_concurrent_withdrawal"]
    tests(*[prefix+n for n in selected])
