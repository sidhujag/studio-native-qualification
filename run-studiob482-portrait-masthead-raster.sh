#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 8cf77a4f8519b4fd5d40fa0373c5c35bbd55d79e
test "$(git rev-parse 'HEAD^{tree}')" = 7575d7bd9eb6820a58eb6c6394cce45b0729049b
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='^Portrait picker · (complete|mounted) focused option|^Team masthead · enlarged identity, navigation and activity' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
