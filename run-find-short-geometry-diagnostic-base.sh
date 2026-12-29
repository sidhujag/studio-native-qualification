#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 5d4f13c8de7d0c33d31c428950f0101167c1424d
test "$(git rev-parse 'HEAD^{tree}')" = 7557586b9807c18d185ff24dd9c8fa8b51fdd3db
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Find · enlarged short author contact keeps owned pending and error readable at 320x240' tests/apps_find.cjs
test -z "$(git status --porcelain)"
