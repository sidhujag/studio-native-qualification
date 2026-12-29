#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 242e1bad258dce34d65509d6cb070d7ac8918d6e
test "$(git rev-parse 'HEAD^{tree}')" = 43ece68359a00feb1a09515a92a67126bc5d5cd4
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Agent2 current invitation|Email invitation · delivery pulse retains|Email invitation · background pulse does not focus|Email invitation · reissue and revoke pin|Email invitation · lost receipt' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
