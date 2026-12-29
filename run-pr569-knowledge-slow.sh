#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b5d9ab15f3a27467c38f624a981957e23af64b17
test "$(git rev-parse 'HEAD^{tree}')" = 2d1f8d9f029e26fee6ad8a6eb3452b72125b6ebb
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Knowledge paging reader context · (320|1180) (stationary|clipped|raw|raw return|key|slow stationary|slow raw|raw slow|slow wheel|wheel slow|resize stationary|failure raw|invalidated motion|newer|refocus)$|Knowledge.*(retained|current).*Retry' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
