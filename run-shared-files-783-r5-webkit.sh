#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 628070c36448a393ba4a8f3e15c796f1feed8171
test "$(git rev-parse 'HEAD^{tree}')" = ab4183a5b68f55ddd275c2d15d728bb25e039eb8
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Shared Files text reader ·|Shared Files authored lines' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
