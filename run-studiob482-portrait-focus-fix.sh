#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = fbb0d563da2fbe9be98a9057d68b3dee4a2bd150
test "$(git rev-parse 'HEAD^{tree}')" = 1dba1bfccaca6c4f0d3fbf5b335a81510ecaa651
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Portrait picker · (complete|mounted) focused option' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
