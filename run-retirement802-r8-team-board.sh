#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 57061de2f2eae78b178a307bc1e4c6a28904256e
test "$(git rev-parse 'HEAD^{tree}')" = 4c86945ad0c1444422fbb11e5f2848dbfe8b6673
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if test "$MODE" = webkit; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-reporter=tap --test-name-pattern='Team reader ·|Team Work · resize before Next' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
