#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 64360fc2a492ad9b521e4df149dec64a532b8796
test "$(git rev-parse 'HEAD^{tree}')" = 6fa0309f22913684665d3b40f1f1d1ffea42623d
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Portrait picker · (complete|mounted) focused option' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
