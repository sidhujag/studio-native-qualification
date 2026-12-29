#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 28c58723fd6585392dc3ae3c46b57dfdca3dba4f
test "$(git rev-parse 'HEAD^{tree}')" = ece51c1931961117d66c1986555190378d7be1f8
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Find ranking restart|Lesson paging|Independent passive Find' tests/apps_find.cjs
test -z "$(git status --porcelain)"
