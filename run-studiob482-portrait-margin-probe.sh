#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 712bb0538f2cbf879dae8d62ba34eeadab434d6f
test "$(git rev-parse 'HEAD^{tree}')" = 9e3b05cd139a20a0b17b1147e8b0221b5877f04a
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Portrait picker · (complete|mounted) focused option (320x240|568x300) text=2' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
