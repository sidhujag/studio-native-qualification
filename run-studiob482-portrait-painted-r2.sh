#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = fa659a3289b5a3f535e495552ee705f9df70f5d1
test "$(git rev-parse 'HEAD^{tree}')" = af27f9d3f03020da9ccbeaee58f43d7b6483a753
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Portrait picker · (complete|mounted) focused option' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
