#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4795e110aa82d17dfc2a27982fa746377e10d99b
test "$(git rev-parse 'HEAD^{tree}')" = 607442149afa4b76e91954a6da36adec967fbf74
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='^Team masthead · enlarged identity, navigation and activity' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
