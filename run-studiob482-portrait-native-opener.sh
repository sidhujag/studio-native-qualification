#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = e3be28a8f72c09c05d1f2cfc1d21a853eb947de7
test "$(git rev-parse 'HEAD^{tree}')" = 0d6f337c573deb53fbc65405348892a7c6fb280f
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Portrait picker · complete focused option' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
