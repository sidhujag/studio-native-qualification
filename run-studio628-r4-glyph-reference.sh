#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = cb0960cbe7d34238c0b986bbdb9da8862adf5ff7
test "$(git rev-parse 'HEAD^{tree}')" = 57222eab1be436844a5066eda8f25940d6b5d2c6
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Team text ink|Team masthead · enlarged|Team Work · adjacent clocks|Team Work · a failed page brings Retry|Team Work · delayed page failure respects' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
