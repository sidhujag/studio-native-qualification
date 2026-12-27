#!/usr/bin/env bash
set -euo pipefail
cd "$CI_WORK/source"
bin=/usr/lib/postgresql/19/bin
export PATH="$bin:$CI_WORK/venv/bin:/usr/local/bin:/usr/bin:/bin"
port=55489
p=$(mktemp -d "$CI_WORK/pg-XXXXXX")
log="$CI_WORK/postgresql.log"
trap '"$bin/pg_ctl" -D "$p" -m fast -w stop >/dev/null 2>&1 || true; rm -rf "$p"' EXIT
"$bin/initdb" -D "$p" -L /usr/share/postgresql/19 -U studio_admin -A trust --locale=C.UTF-8 >/dev/null
"$bin/pg_ctl" -D "$p" -l "$log" -o "-h 127.0.0.1 -p $port -k '' -c shared_buffers=64MB -c max_connections=96 -c max_locks_per_transaction=2048 -c max_wal_size=512MB -c checkpoint_completion_target=0.2 -c fsync=on -c synchronous_commit=on" -w start
"$CI_WORK/venv/bin/python" -B - <<'PY'
import psycopg
with psycopg.connect('postgresql://studio_admin@127.0.0.1:55489/postgres?sslmode=disable',autocommit=True) as db:
    db.execute('CREATE ROLE studio_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS')
    db.execute('CREATE DATABASE studio_fixture OWNER studio_app')
with psycopg.connect('postgresql://studio_admin@127.0.0.1:55489/studio_fixture?sslmode=disable',autocommit=True) as db:
    db.execute('CREATE SCHEMA studio_extensions')
    db.execute('CREATE EXTENSION vector WITH SCHEMA studio_extensions')
    db.execute('GRANT USAGE ON SCHEMA studio_extensions TO studio_app')
    assert db.execute("SELECT current_setting('server_version_num')::int,extversion FROM pg_extension WHERE extname='vector'").fetchone()==(190000,'1.0.0')
PY
export STUDIO_TEST_PG_URL='postgresql://studio_app@127.0.0.1:55489/studio_fixture?sslmode=disable'
export STUDIO_PGVECTOR=1 STUDIO_TEST_RTC=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
echo "R18_VOICE_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}')"
test "$(git rev-parse HEAD)" = d02b4588a5fd40ff114ae2aa61e3c234e4f94ff5
test "$(git rev-parse 'HEAD^{tree}')" = 6bc6efc4ae134ff5ebc30d140d4a6230e1f04c8c
test -z "$(git status --porcelain)"
export PYTHONPATH="$CI_WORK/source"
test "$(git rev-parse HEAD:tests/test_actor_audio_brain.py)" = aab844b457fbd55770661581fd9051485c45ecf9
"$CI_WORK/venv/bin/python" -B -m unittest -v tests.test_actor_audio_brain tests.test_meet_handoff tests.test_agent_live_sdk tests.test_agent_anam tests.test_agent_anam_transport
test -z "$(git status --porcelain)"
