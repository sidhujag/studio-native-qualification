#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 3a1289e2fa7bd688574ff00cee726dac7f32fa26
test "$(git rev-parse 'HEAD^{tree}')" = 8787ecc722cfdd357d20157a7a3f1ad6526e5f26
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Independent onboarding pending destination' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
