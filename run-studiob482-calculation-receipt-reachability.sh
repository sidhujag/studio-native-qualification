#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = cf11189fda88e9db30cbb4715c4857233dd4239f
test "$(git rev-parse 'HEAD^{tree}')" = 480f05d0194b2e6e6114b34df53774dfcf2be111
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Calculation enlarged keyboard · wheel reaches receipt footer' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
