set -euo pipefail
cd "$CI_WORK/source"
test "$(git hash-object tests/test_agent_reminders.py)" = d190baaddf112ecfc7c826f30c8dbec2bdf6a402
cat "$CI_WORK/studio-timer-pause-red-suffix.py" >> tests/test_agent_reminders.py
test "$(git hash-object tests/test_agent_reminders.py)" = d49f432a0254917b3c83f169f35bb98c9ef72fae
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
groups=json.loads("[{\"module\":\"tests.test_agent_reminders.Reminders.test_pause_resume_preserves_unleased_native_timer_due_time\",\"defined_ids\":[\"tests.test_agent_reminders.Reminders.test_pause_resume_preserves_unleased_native_timer_due_time\"],\"red\":true},{\"module\":\"tests.test_agent_reminders.Reminders.test_explicit_lease_recovery_preserves_unleased_native_timer_due_time\",\"defined_ids\":[\"tests.test_agent_reminders.Reminders.test_explicit_lease_recovery_preserves_unleased_native_timer_due_time\"],\"red\":true},{\"module\":\"tests.test_agent_reminders.Reminders.test_independent_timer_and_actual_work_continue_then_wake_after_restart\",\"defined_ids\":[\"tests.test_agent_reminders.Reminders.test_independent_timer_and_actual_work_continue_then_wake_after_restart\"],\"red\":false},{\"module\":\"tests.test_agent_reminders.Reminders.test_explicit_cancel_only_pending_and_other_work_unchanged\",\"defined_ids\":[\"tests.test_agent_reminders.Reminders.test_explicit_cancel_only_pending_and_other_work_unchanged\"],\"red\":false},{\"module\":\"tests.test_agent_iterative.Loops.test_competing_worker_and_pause_recover_same_decision\",\"defined_ids\":[\"tests.test_agent_iterative.Loops.test_competing_worker_and_pause_recover_same_decision\"],\"red\":false},{\"module\":\"tests.test_agent_iterative.Loops.test_unarmed_lease_cannot_run_loop_or_block_ordinary_goals\",\"defined_ids\":[\"tests.test_agent_iterative.Loops.test_unarmed_lease_cannot_run_loop_or_block_ordinary_goals\"],\"red\":false}]")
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
assert result.testsRun==1 and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
if group['red']:
    assert len(result.failures)==1 and not result.errors
    case,trace=result.failures[0]
    assert case.id()==actual[0]
    assert "('completed', 2) != ('idle', 1)" in trace and 'Recovered an unleased timer before its due time.' in trace,trace
    print('EXPECTED_EARLY_NATIVE_TIMER_DISPATCH',case.id(),flush=True)
else:
    assert result.wasSuccessful(),(group['module'],result.failures,result.errors)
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
git checkout -- tests/test_agent_reminders.py
test "$(git hash-object tests/test_agent_reminders.py)" = d190baaddf112ecfc7c826f30c8dbec2bdf6a402
test -z "$(git status --porcelain)"
test "$(git rev-parse HEAD)" = "$STUDIO_QUAL_HEAD"
test "$(git write-tree)" = "$STUDIO_QUAL_TREE"
git diff --exit-code
