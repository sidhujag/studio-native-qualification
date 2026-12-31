set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
if test "$LANE" = baseline_fresh; then
  cd "$CI_WORK/baseline"
  test "$(git rev-parse HEAD)" = 1136716d560b6c877bfc75172e47221183d02f7e
  test "$(git write-tree)" = 2ecff9e6ee45a85f4d0dc03995944974827bda9b
  test -z "$(git status --porcelain)"
  test "$(git hash-object studio/agent_memory.py)" = 20716656317235ab9fa103adef247f63b5a3c7e3
  test "$(git hash-object studio/agent_observation_turn.py)" = 6fc88f4626d09d83e311ae8fcdcc6159b36f0494
  test ! -e tests/test_agent_base_memory.py
  cp "$CI_WORK/source/tests/test_agent_base_memory.py" tests/test_agent_base_memory.py
  test "$(git hash-object tests/test_agent_base_memory.py)" = 3f7dbfafa71f74dff85008e2adb20ea258636e75
  "$CI_WORK/venv/bin/python" -B - <<'PY'
from pathlib import Path
p=Path('tests/test_agent_base_memory.py')
source=p.read_text()
probe='    assert agent_observation_turn.scope(db) is None\n    assert all(agent_observation_turn._source_scope(db,agent,s) is None\n               for s in agent_observation_turn.SOURCES)\n'
assert source.count(probe)==1
p.write_text(source.replace(probe,''))
PY
  test "$(git hash-object tests/test_agent_base_memory.py)" = dfb2bab3a45cdba80c578c51912b426ea58b0ab6
  "$CI_WORK/venv/bin/python" -B - <<'PY'
import unittest
name='tests.test_agent_base_memory.BaseMemory.test_fresh_standalone_memory_private_turn_without_signed_sdk'
suite=unittest.defaultTestLoader.loadTestsFromName(name)
assert suite.countTestCases()==1
result=unittest.TextTestRunner(verbosity=2).run(suite)
assert result.testsRun==1 and len(result.failures)==1 and not result.errors and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
case,trace=result.failures[0]
assert case.id()==name
assert "ModuleNotFoundError: No module named 'cryptography'" in trace and 'agent_memory.py' in trace and 'agent_observation_turn.py' in trace and 'agent_arrival.py' in trace,trace
assert 'BASE_MEMORY_LOCAL_NOTE_WORK_REFLECTION_AND_PAD' not in trace
print('BASELINE_EXPECTED_FRESH_RED',case.id(),flush=True)
PY
  test "$(git status --porcelain)" = '?? tests/test_agent_base_memory.py'
  rm tests/test_agent_base_memory.py
  test -z "$(git status --porcelain)"
  test "$(git write-tree)" = 2ecff9e6ee45a85f4d0dc03995944974827bda9b
  exit 0
fi
cd "$CI_WORK/source"
bin=/usr/lib/postgresql/19/bin
export PATH="$bin:$CI_WORK/venv/bin:/usr/local/bin:/usr/bin:/bin"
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
with open(os.path.join(os.environ['CI_WORK'],'studio-base-memory-native-manifest.json')) as infile:
    lanes=json.load(infile)
all_ids=[g['module']+'.'+name for groups in lanes.values() for g in groups for name in g['names']]
assert len(lanes)==7 and len(all_ids)==len(set(all_ids))==105
groups=lanes[os.environ['LANE']]
for group in groups:
    group['defined_ids']=[group['module']+'.'+name for name in group.pop('names')]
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
