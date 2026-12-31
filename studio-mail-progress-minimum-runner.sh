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
import json
groups=[dict(module='tests.test_agent_mail_progress.MailProgress.test_retired_group_draft_yields_to_affordable_owner_mail_without_releasing_the_slot',defined_ids=['tests.test_agent_mail_progress.MailProgress.test_retired_group_draft_yields_to_affordable_owner_mail_without_releasing_the_slot'])]
runner=r"""
import json,sys,unittest
from unittest.mock import patch
from studio import agent_arrival,agent_arrival_mail as mail,agent_mail_context as context,agent_inference as ai
from tests.test_agent_mail_progress import MailProgress
group=json.loads(sys.argv[1])
name='test_retired_group_draft_yields_to_affordable_owner_mail_without_releasing_the_slot'
case=MailProgress(name)
assert case.id()==group['defined_ids'][0]
records={'quote':[],'allowance':[],'return':[],'actions':[]}
base_allowance=ai._allowance
base_bound=ai.message_bound
base_price=context.price
base_run=mail.run_one
base_call=agent_arrival.call
base_grant=MailProgress.grant
run_number=0
def grant(self,budget):
    return base_grant(self,79 if budget==70 else budget)
def show(label,data):
    print(label,json.dumps(data,sort_keys=True),flush=True)
def allowance(option,window,inputs,outputs):
    value=base_allowance(option,window,inputs,outputs)
    data=dict(run=run_number,route=option['route'],budget=option['budget_micros'],input_rate=option['input_rate'],
              output_rate=option['output_rate'],input_bound=inputs,output_limit=outputs,
              window=list(window),**value)
    records['allowance'].append(data)
    show('MAIL_ALLOWANCE',data)
    return value
def bound(*args,**kw):
    value=base_bound(*args,**kw)
    show('MAIL_MESSAGE_BOUND',dict(route=kw['route'],input_bound=value,peer_reply=kw.get('peer_reply')))
    return value
def price(db,agent,msg,seat,options,frame,**kw):
    value=base_price(db,agent,msg,seat,options,frame,**kw)
    data=dict(run=run_number,event=msg['id'],kind=msg['kind'],result={k:value[k] for k in
         ('route','available','reserve_micros','remaining_micros','reason','input_too_large','retry_at') if k in value})
    records['quote'].append(data)
    show('MAIL_PRICE',data)
    return value
def call(agent,action,*args,**kw):
    records['actions'].append(action)
    return base_call(agent,action,*args,**kw)
def run_one(*args,**kw):
    global run_number
    run_number+=1
    try:
        value=base_run(*args,**kw)
    except OSError as exc:
        data=dict(run=run_number,exception=type(exc).__name__,message=str(exc))
        records['return'].append(data)
        show('MAIL_RUN_RESULT',data)
        raise
    data={k:value[k] for k in ('state','event','reason','inactive','unspent','confirmed_wait') if k in value}
    data['run']=run_number
    records['return'].append(data)
    show('MAIL_RUN_RESULT',data)
    return value
with patch.object(ai,'_allowance',side_effect=allowance),patch.object(ai,'message_bound',side_effect=bound), \
     patch.object(context,'price',side_effect=price),patch.object(mail,'run_one',side_effect=run_one), \
     patch.object(agent_arrival,'call',side_effect=call),patch.object(MailProgress,'grant',grant):
    result=unittest.TextTestRunner(verbosity=2).run(case)
assert result.testsRun==1 and not result.errors and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
assert records['quote'] and records['allowance'] and records['return'],records
summary=dict(test=case.id(),passed=result.wasSuccessful(),model_calls=case.model.call_count,
             deliver_actions=records['actions'].count('deliver'),quotes=records['quote'],returns=records['return'])
show('MAIL_MINIMUM_FIXTURE_OUTCOME',summary)
assert result.wasSuccessful() and case.model.call_count==2,summary
first=[q for q in records['allowance'] if q['run']==1 and q['input_bound']>0]
assert first and first[0]['budget']==first[0]['reserve_micros']==79 and first[0]['affordable'],first
assert records['return'][0]['exception']=='OSError',records['return']
next_allowances=[q for q in records['allowance'] if q['run']==2 and q['input_bound']>0]
assert any(not q['affordable'] and q['reserve_micros']>q['remaining_micros'] for q in next_allowances),next_allowances
assert any(q['affordable'] and q['reserve_micros']<=q['remaining_micros'] for q in next_allowances),next_allowances
show('MAIL_MINIMUM_BOUNDARY_CONFIRMED',dict(first=first,after=next_allowances))
print('QUAL_MODULE_PASS',group['module'],1,flush=True)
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
