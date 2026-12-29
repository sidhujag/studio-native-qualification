#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7285684f312f3fd6febcac507bfb59b34fcee4ca
test "$(git rev-parse 'HEAD^{tree}')" = 7ae05dcc6d55665cf36be0f71164a68590b6696e
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
a=0; b=0
node --test --test-name-pattern='^Private response · delayed chat read after replacement$|^Private response · delayed Apps read after replacement$' tests/apps_shell.cjs || a=$?
node --test --test-name-pattern='^Public task directory ·' tests/participants.cjs || b=$?
test -z "$(git status --porcelain)"
test "$a" -eq 0 && test "$b" -eq 0
