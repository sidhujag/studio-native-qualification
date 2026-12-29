#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 2cca6cff936d9ffd768e28444de74ed322926499
test "$(git rev-parse 'HEAD^{tree}')" = 7350170d84e9abcbf772c6e0c5bd875aed37eae7
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Portrait picker · (complete|mounted) focused option (320x240|568x300) text=2' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
