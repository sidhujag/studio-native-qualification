#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 360ce982a4bb9473bad3ef6193adc18fc72a5256
test "$(git rev-parse 'HEAD^{tree}')" = c99a1050d25e1071a7853827ab2ed236a796e6b6
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
for trial in $(seq 1 12); do echo "WORK_FOCUS_TRIAL=$trial"; node --test --test-name-pattern='Independent Work entry origin · cancel Settings at 320' tests/cloud_portal.cjs; done
test -z "$(git status --porcelain)"
