#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 47b66f861f7c507828ccfbe719359c48f4a1b43b
test "$(git rev-parse 'HEAD^{tree}')" = fa2efeda9bebc4281a4c1d3ced9b63e543d5d753
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact|Independent Find restored contact|Find current people.*focused contact reader|Team Work · (full history|history keeps|first view)|Team Work.*Back|Channel thread quote|Agent2 Meet retirement reader focus|Agent2 Permission draft stale reader' tests/apps_find.cjs tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
