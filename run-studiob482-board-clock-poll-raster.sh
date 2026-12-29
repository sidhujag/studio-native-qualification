#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 380452fe085759b320df1bb7a2c1785d0477e48d
test "$(git rev-parse 'HEAD^{tree}')" = 1384015ffa1c69115b345b542d7e983d8c8303a4
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='^Team Work · (adjacent clocks keep title|one snapshot per page turn)' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
