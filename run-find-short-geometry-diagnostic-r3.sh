#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7feef2dfb324d47029a4ff53ba5e514d4837d51f
test "$(git rev-parse 'HEAD^{tree}')" = b234f5d469ba82468de3881bbc26279b02f1e293
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Find · enlarged short author contact keeps owned pending and error readable at 320x240' tests/apps_find.cjs
test -z "$(git status --porcelain)"
