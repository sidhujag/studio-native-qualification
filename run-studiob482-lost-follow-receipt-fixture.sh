#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c5cb819a63bdaea47ccd51cde1f43cf013028b2f
test "$(git rev-parse 'HEAD^{tree}')" = cbe8d893368c75989735c4a0dea5585c9ecc6f30
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='A committed Follow with a lost response shows the confirmed preference' tests/apps_native_panel.cjs
test -z "$(git status --porcelain)"
