#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 65098559ea70e7b8fb901b1d9c93f8af9e5dfd07
test "$(git rev-parse 'HEAD^{tree}')" = f18fe668930b543da15584d5323867ae307d7857
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Team text ink|Team masthead · enlarged|Team Work · adjacent clocks|Team Work · a failed page brings Retry|Team Work · delayed page failure respects' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
