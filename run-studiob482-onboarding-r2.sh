#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 72e212032e56fa2733d4c912b9472225fe7ce563
test "$(git rev-parse 'HEAD^{tree}')" = 5957761805ac83e8e21892c8ce2fd38285033322
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Independent onboarding pending destination' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
