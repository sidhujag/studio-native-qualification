#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7b24b60db3c260bc052c5aba14c82f3adb7a34e1
test "$(git rev-parse 'HEAD^{tree}')" = 5bce39ca7fa315a6b188d8bdde09246028629b71
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Agent2 Calculation examples|Calculation.*(repair|receipt|recovery|example|focus)|Calculation' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
