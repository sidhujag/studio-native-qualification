#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = a1e569b0d27b52674fa9417299f237784e4086f5
test "$(git rev-parse 'HEAD^{tree}')" = 63a9e68af0b1e9b40330035e9c92060c5b75372b
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Agent2 Community Spanish outcome draft|Community contributions|Community invitations|Community read recovery|Community focus · generic selection|Community focus · invalidated cohort selection|Community passive selection · es-zksys|Community passive selection · unrelated update|Community focus · passive unrelated project|Community owner confirms' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
