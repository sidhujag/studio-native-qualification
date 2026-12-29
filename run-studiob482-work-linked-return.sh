#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 056fea23c5e56b1aa2a4e5337b9dfcff60729b05
test "$(git rev-parse 'HEAD^{tree}')" = 8ed9e27caf30cbf8f62759ff9ab881ab820038c9
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Work linked discussion return|Work contact · one exact Message|Work return · an interrupted briefing|Team tasks · only the chosen discussion' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
