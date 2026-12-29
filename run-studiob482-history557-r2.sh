#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 44d36221a83825332bcf9d1f71cfefe343b191b0
test "$(git rev-parse 'HEAD^{tree}')" = ee8f606222ac0618e05a7ea0f16254ab75e51cb0
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Team Work · (full history|history keeps|first view)|Team Work.*(History|history|Back)' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
