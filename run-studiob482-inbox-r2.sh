#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = acbb7f60161d2af976eb2ab681195206f3fba892
test "$(git rev-parse 'HEAD^{tree}')" = 00d6a6e86f326f92f4e229a946ad161de4364b7e
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='[Cc]leanup|[Ii]nbox.*feedback' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
