#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 6cad28f8c7ed85f68fd9c216c33da2860c6e8897
test "$(git rev-parse 'HEAD^{tree}')" = 6ee366547659e3a35c7504904c60b35d06d68a9f
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
for trial in $(seq 1 6); do echo "WORK_FOCUS_TRIAL=$trial"; node --test --test-name-pattern='Independent Work entry origin · cancel Settings at 320' tests/cloud_portal.cjs; done
test -z "$(git status --porcelain)"
