#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = fea52e6462beda5fecc9bbe1bfde30ca6aadae3b
test "$(git rev-parse 'HEAD^{tree}')" = 78d7e7f72fff59b5d26ee23dc847dfd54c4f8112
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Calculation enlarged keyboard · wheel reaches receipt footer 320×240' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
