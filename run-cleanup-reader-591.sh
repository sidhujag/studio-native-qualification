#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 5fcae363e3efe86a8722d032a7473e2191d4e2b0
test "$(git rev-parse 'HEAD^{tree}')" = fdcc40de28021e46561111ee507cb3659b793b14
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Agent2 cleanup|Agent2 independent cleanup|Empty archives|Inbox.*(organize|archive|trash)|Quiet channels' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
