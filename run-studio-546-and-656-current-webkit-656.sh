#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7285684f312f3fd6febcac507bfb59b34fcee4ca
test "$(git rev-parse 'HEAD^{tree}')" = 7ae05dcc6d55665cf36be0f71164a68590b6696e
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='^Apps inputs ·|^Private response ·' tests/apps_shell.cjs
node --test --test-name-pattern='^Public task directory ·' tests/participants.cjs
test -z "$(git status --porcelain)"
