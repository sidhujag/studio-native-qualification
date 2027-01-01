set -euo pipefail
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
cases=[["tests.test_replay_route_pages.ChronologicalRoutes",2]]
cases.extend([["tests.test_event_replay.Events",10],["tests.test_event_replay_scale.PostgresReplayScope",11],["tests.test_native_inbox_buffer.NativeInboxBuffer",1],["tests.test_reference_events.LocalObservations.test_pause_does_not_widen_group_audience_or_rejoin_history",1],["tests.test_explicit_communication_replay.ExplicitCommunication.test_explicit_native_group_title_and_body_survive_later_event_and_cold_cursor",1],["tests.test_explicit_communication_replay.ExplicitCommunication.test_proven_authorship_never_reopens_removed_simulated_private_or_inferred_sources",1]])
if os.environ["LANE"]=="dense-pressure":
    cases=[["qualification-test_pressure",1]]
elif os.environ["LANE"]=="rejected-pressure":
    cases=[["qualification-test_rejected_pressure",1]]
else:
    assert os.environ["LANE"]=="direct" and sum(x[1] for x in cases)==27
runner=r"""
import os,sys,unittest
name,count=sys.argv[1],int(sys.argv[2])
suite=unittest.defaultTestLoader.loadTestsFromName(name)
def ids(tests):
    for test in tests:
        if isinstance(test,unittest.TestSuite):
            yield from ids(test)
        else:
            yield test.id()
actual=list(ids(suite))
assert len(actual)==count==len(set(actual))==suite.countTestCases(),(name,actual,count)
assert all("_FailedTest" not in i for i in actual),actual
result=unittest.TextTestRunner(verbosity=2).run(suite)
assert result.testsRun==count and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
assert result.wasSuccessful(),(result.failures,result.errors)
print("QUAL_CONTROL_PASS",name,count,flush=True)
"""
for i,(name,count) in enumerate(cases):
    database=f'studio_apps_lane_{i}'
    with psycopg.connect(admin,autocommit=True) as db:
        db.execute(sql.SQL('CREATE DATABASE {} WITH TEMPLATE studio_fixture OWNER studio_app').format(sql.Identifier(database)))
    dsn=f'postgresql://studio_app@127.0.0.1:55489/{database}?sslmode=disable'
    with psycopg.connect(dsn) as db:
        assert db.info.hostaddr=='127.0.0.1' and db.info.dbname==database
        assert db.execute("SELECT current_user, NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls) FROM pg_roles WHERE rolname=current_user").fetchone()==('studio_app',True)
    try:
        if name.startswith("qualification-"):
            script="import os,runpy,sys,unittest; x=runpy.run_path(os.path.join(os.environ['CI_WORK'],'replay-pressure.py')); r=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([x['ReplayRoutePressure'](sys.argv[1])])); assert r.wasSuccessful() and r.testsRun==1 and not r.skipped and not r.expectedFailures and not r.unexpectedSuccesses"
            subprocess.run([sys.executable,'-B','-c',script,name.removeprefix('qualification-')],env=dict(os.environ,STUDIO_TEST_PG_URL=dsn),check=True,timeout=1800)
        else:
            subprocess.run([sys.executable,'-B','-c',runner,name,str(count)],env=dict(os.environ,STUDIO_TEST_PG_URL=dsn),check=True,timeout=1800)
    finally:
        with psycopg.connect(admin,autocommit=True) as db:
            deadline=time.monotonic()+30
            while db.execute('SELECT 1 FROM pg_stat_activity WHERE datname=%s',(database,)).fetchone():
                if time.monotonic()>=deadline:
                    raise RuntimeError('Disposable lane still has sessions: '+database)
                time.sleep(0.1)
            db.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(database)))
print("QUAL_REPLAY_TOTAL",os.environ["LANE"],sum(x[1] for x in cases),0,flush=True)
PY
test "$(git rev-parse HEAD)" = "$STUDIO_QUAL_HEAD"
test "$(git write-tree)" = "$EXPECTED_TREE"
git diff --exit-code
test -z "$(git status --porcelain)"
