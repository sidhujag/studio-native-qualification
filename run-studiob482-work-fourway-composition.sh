#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = f2c7a865cc7b13a7ec94851546fac564c494c92f
test "$(git rev-parse 'HEAD^{tree}')" = bc0be12109d186ca77787d02b88e4a0e5f797e28
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Work linked discussion return|Work contact · one exact Message|Work return · an interrupted briefing|Team tasks · only the chosen discussion|Agent2 Task submissions|Agent2 Task stream pager|Agent2 independent task pager ownership|Agent2 Task pager passive changed ownership|Agent2 Task pager actual resize|Agent2 objective report reader|Independent Work entry origin|Independent onboarding pending destination' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
