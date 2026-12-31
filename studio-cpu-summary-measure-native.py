"""Read exact signed CPU report projections in a disposable native PostgreSQL fixture."""
from tests.test_peer_compute import Queue, authorize, sample, NOW
from studio import org_peer_compute as cpu, client_peer_numeric as numeric
from studio.agent_store import encode
import json

class Measure(Queue):
    def test_signed_postgres_projection_row_content(self):
        suffix="result=[10**23+i for i in range(64)]\nprint(result)"
        program="# "+"ordinary synthetic numeric note ".ljust(6000-len(suffix)-3," ")+"\n"+suffix
        self.assertEqual(len(program.encode()),6000)
        self.assertEqual(numeric.program(program),program)
        purposes=('Review "café" 漢字','Line one\nLine two','NFD E\u0301, emoji 🧪, quote \\\\ "','Tab\tvalue')
        with self.write() as db:
            grants=[]
            for i in range(8):
                now=NOW+i*4
                sample(db,now)
                if grants:
                    cpu.decide(db,now,dict(action="revoke",id=grants[-1],operation=f"close-{i}"),deployment="fixture")
                view=authorize(db,now,limit=8,operation=f"measure-grant-{i}")
                grant=next(g["id"] for g in view["grants"] if g["actor"]=="auxpow" and not g["revoked"])
                grants.append(grant)
                self.token=self.member.call(db,now,action="status")["grants"][0]["grant"]
                for j in range(8):
                    self.submit(db,key=f"measure-{i}-{j}",now=now,program=program,purpose=purposes[j%4]+" "+str(i*8+j))
            status=self.member.call(db,now,action="status")
            old=list(db.execute("SELECT * FROM org_peer_cpu_jobs WHERE grant_id=%s ORDER BY id DESC",(grant,)))
            new=list(db.execute("""SELECT id,grant_id,state,created,started,finished FROM org_peer_cpu_jobs
                WHERE grant_id=%s ORDER BY id DESC""",(grant,)))
            self.assertEqual(len(old),8)
            self.assertEqual(status["jobs"],[cpu._summary(row) for row in old])
            self.assertEqual([dict(r) for r in new],status["jobs"])
            def size(rows):
                return sum(len(encode(dict(row)).encode()) for row in rows)
            old_own,new_own=size(old),size(new)
            old=list(db.execute("""SELECT * FROM org_peer_cpu_jobs
                WHERE grant_id = ANY(%s::bigint[]) ORDER BY id DESC LIMIT 64""",(grants,)))
            new=list(db.execute("""SELECT id,grant_id,state,created,started,finished,program_sha256,
                request::jsonb->'data'->>'purpose' AS purpose FROM org_peer_cpu_jobs
                WHERE grant_id = ANY(%s::bigint[]) ORDER BY id DESC LIMIT 64""",(grants,)))
            self.assertEqual(len(old),64)
            self.assertEqual([dict(r) for r in new],[dict(cpu._summary(r),program_sha256=r["program_sha256"],
                purpose=json.loads(r["request"])["data"]["purpose"]) for r in old])
            for report in (cpu.owner(db,now,deployment="fixture"),cpu.overview(db,"protocol",now,deployment="fixture")):
                self.assertEqual([{k:j[k] for k in new[0].keys()} for j in report["jobs"]],[dict(r) for r in new])
            self.assertFalse(cpu.overview(db,"marketing",now,deployment="fixture")["jobs"])
            old_report,new_report=size(old),size(new)
            self.assertLess(new_own,old_own)
            self.assertLess(new_report,old_report)
            print("PG_SIGNED_ROW_CONTENT_BYTES",dict(own_rows=8,own_old=old_own,own_projected=new_own,
                report_rows=64,report_old=old_report,report_projected=new_report),flush=True)
