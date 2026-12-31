set -euo pipefail
cd "$CI_WORK/source"
bin=/usr/lib/postgresql/19/bin
export PATH="$bin:$CI_WORK/venv/bin:/usr/local/bin:/usr/bin:/bin"
export PYTHONPATH="$CI_WORK/source"
export STUDIO_PGVECTOR=1 STUDIO_TEST_RTC=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
port=55489
pgdata=$(mktemp -d "$CI_WORK/pg-XXXXXX")
trap '"$bin/pg_ctl" -D "$pgdata" -m fast -w stop >/dev/null 2>&1 || true; rm -rf "$pgdata"' EXIT
"$bin/initdb" -D "$pgdata" -L /usr/share/postgresql/19 -U studio_admin -A trust --locale=C.UTF-8 >/dev/null
"$bin/pg_ctl" -D "$pgdata" -l "$CI_WORK/postgresql.log" -o "-h 127.0.0.1 -p $port -k '' -c shared_buffers=64MB -c max_connections=96 -c max_locks_per_transaction=2048 -c max_wal_size=512MB -c checkpoint_completion_target=0.2 -c fsync=on -c synchronous_commit=on" -w start
"$CI_WORK/venv/bin/python" -B - <<'PY'
import os, subprocess, sys, time, psycopg
from psycopg import sql
admin = 'postgresql://studio_admin@127.0.0.1:55489/postgres?sslmode=disable'
template = 'postgresql://studio_admin@127.0.0.1:55489/studio_fixture?sslmode=disable'
with psycopg.connect(admin, autocommit=True) as db:
    assert db.info.hostaddr == '127.0.0.1'
    db.execute('CREATE ROLE studio_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS')
    db.execute('CREATE DATABASE studio_fixture OWNER studio_app')
with psycopg.connect(template, autocommit=True) as db:
    db.execute('CREATE SCHEMA studio_extensions')
    db.execute('CREATE EXTENSION vector WITH SCHEMA studio_extensions')
    db.execute('GRANT USAGE ON SCHEMA studio_extensions TO studio_app')
    assert db.execute("SELECT current_setting('server_version_num')::int,extversion FROM pg_extension WHERE extname='vector'").fetchone() == (190000, '1.0.0')
    print('POSTGRES_FIXTURE', db.execute('SELECT version()').fetchone()[0], 'vector 1.0.0', flush=True)
import json
import glob
lanes={}
for part in sorted(glob.glob(os.path.join(os.environ['CI_WORK'],'studio-1508-current-origin-shape-r2-native-part*.json'))):
    with open(part) as infile:
        chunk=json.load(infile)
    assert not set(lanes)&set(chunk)
    lanes.update(chunk)
all_ids=[g['module']+('.'+name if name else '') for groups in lanes.values() for g in groups for name in g['names']]
assert len(lanes)==5 and len(all_ids)==len(set(all_ids))==244
groups=lanes[os.environ['LANE']]
for group in groups:
    group['defined_ids']=[group['module']+('.'+name if name else '') for name in group.pop('names')]
runner=r"""
import json,sys,unittest
group=json.loads(sys.argv[1])
suite=unittest.defaultTestLoader.loadTestsFromName(group['module'])
def leaves(s):
    if isinstance(s,unittest.TestSuite):
        for part in s: yield from leaves(part)
    else: yield s.id()
actual=list(leaves(suite))
assert len(actual)==len(set(actual)), (group['module'],actual)
assert set(group['defined_ids'])==set(actual),(group['module'],set(group['defined_ids'])-set(actual),set(actual)-set(group['defined_ids']))
assert actual,group['module']
print('QUAL_DISCOVERED',group['module'],len(actual),json.dumps(actual),flush=True)
result=unittest.TextTestRunner(verbosity=2).run(suite)
assert result.wasSuccessful() and result.testsRun==len(actual) and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses,(group['module'],result.testsRun,len(actual),result.skipped)
print('QUAL_MODULE_PASS',group['module'],len(actual),flush=True)
"""
errors=[]
for i,group in enumerate(groups):
    database=f'studio_meet_lane_{i}'
    with psycopg.connect(admin,autocommit=True) as db:
        db.execute(sql.SQL('CREATE DATABASE {} WITH TEMPLATE studio_fixture OWNER studio_app').format(sql.Identifier(database)))
    dsn=f'postgresql://studio_app@127.0.0.1:55489/{database}?sslmode=disable'
    with psycopg.connect(dsn) as db:
        assert db.info.hostaddr=='127.0.0.1' and db.info.dbname==database
        assert db.execute("SELECT current_user, NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls) FROM pg_roles WHERE rolname=current_user").fetchone()==('studio_app',True)
    try:
        print('QUAL_GROUP_START',group['module'],len(group['defined_ids']),flush=True)
        if os.environ['LANE']=='context' and i==0:
            from pathlib import Path
            target=Path('studio/agent_memory.py')
            candidate=target.read_bytes()
            old=subprocess.check_output(['git','show','HEAD:studio/agent_memory.py'])
            target.write_bytes(old)
            try:
                baseline=r"""
import unittest
case='tests.test_agent_context_evidence.ContextEvidence.test_unsupported_origin_cannot_qualify_a_current_reflection'
result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName(case))
assert result.testsRun==1 and len(result.failures)==3 and not result.errors and not result.skipped
for _,error in result.failures:
    assert 'self.assertEqual(agent_recall.context_evidence(db,key,self.agent),(None,()))' in error,error
print('BASELINE_EXPECTED_UNQUALIFIED_LINEAGE_ACCEPTED 3',flush=True)
"""
                subprocess.run([sys.executable,'-B','-c',baseline],env=dict(os.environ,STUDIO_TEST_PG_URL=dsn),check=True,timeout=900)
            finally:
                target.write_bytes(candidate)
        subprocess.run([sys.executable,'-B','-c',runner,json.dumps(group)],env=dict(os.environ,STUDIO_TEST_PG_URL=dsn),check=True,timeout=900)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
        errors.append((group['module'],str(exc)))
        print('QUAL_GROUP_FAIL',group['module'],str(exc),flush=True)
    finally:
        with psycopg.connect(admin,autocommit=True) as db:
            deadline=time.monotonic()+30
            while db.execute('SELECT 1 FROM pg_stat_activity WHERE datname=%s',(database,)).fetchone():
                if time.monotonic()>=deadline:
                    raise RuntimeError('Disposable lane still has sessions: '+database)
                time.sleep(0.1)
            db.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(database)))
print('QUAL_LANE_TOTAL',os.environ['LANE'],sum(len(g['defined_ids']) for g in groups),len(errors),json.dumps(errors),flush=True)
assert not errors,errors
PY
test "$(git rev-parse HEAD)" = "$STUDIO_QUAL_HEAD"
test "$(git write-tree)" = "$STUDIO_QUAL_TREE"
git diff --exit-code
