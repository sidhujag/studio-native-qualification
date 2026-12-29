#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 02c1a7dd3163b4fc9d59e5a92984afa962563484
test "$(git rev-parse 'HEAD^{tree}')" = f079d8e36093de61589b5b8fef17a7531777d8ec
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Knowledge lost detail|Agent2 independent lost Knowledge detail|Knowledge · (Retry|Next|Load more|read|keep)|Knowledge paging|Knowledge reader|Knowledge · preserve|Knowledge reference' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
