#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 3f45c9df0036fe7d024ffb9359fd2c77a3565e85
test "$(git rev-parse 'HEAD^{tree}')" = 49038793b764b94945ef17b183c60109f130e986
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='^Portrait picker · (complete|mounted) focused option|^Team masthead · enlarged identity, navigation and activity|^Team Work · (adjacent clocks keep title|one snapshot per page turn)' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
