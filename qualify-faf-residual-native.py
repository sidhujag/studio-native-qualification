"""Isolated exact-tree native diagnostics, synthetic fixtures only."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
from psycopg.conninfo import conninfo_to_dict
p=argparse.ArgumentParser()
p.add_argument("--partition",required=True,choices=["baseline","fixed","live"])
p.add_argument("--expected",required=True)
a,_=p.parse_known_args()
expected=json.loads(pathlib.Path(a.expected).read_text())
git=lambda *args:subprocess.check_output(["git",*args],text=True).strip()
assert git("rev-parse","HEAD")==expected["head"]=="fafdb5861ee364a10c732ac44dc564fa1ddef5dc"
assert git("rev-parse","HEAD^{tree}")==expected["tree"]=="5ce2f799162d80a7356e9987370439a614fe85e6"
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
else:
    tests("tests.test_agent_recall","tests.test_agent_history_note_sentences","tests.test_client_terms","tests.test_agent_recall_order","tests.test_agent_recall_preferences")
