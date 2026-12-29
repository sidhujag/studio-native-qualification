#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 104300ae5421bc9b97ba5b83b4c73b9cc6e2cce9
test "$(git rev-parse 'HEAD^{tree}')" = 0d3b94135f065aa6bb714602ff57b06c27328436
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Agent2 Community Spanish outcome draft' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
