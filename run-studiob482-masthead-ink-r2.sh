#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b896a430cee33eb45b62bb182dc0b4ae45f9e491
test "$(git rev-parse 'HEAD^{tree}')" = 6eff156af0e36105ed209ff6f92af617801e6e07
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='^Team masthead · enlarged identity, navigation and activity' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
