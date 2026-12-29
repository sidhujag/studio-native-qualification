#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 65a69bedd4a5d94f83b5b1d248b6fc657faff13f
test "$(git rev-parse 'HEAD^{tree}')" = db04ddb919095b2789e99165e2f282b6846fc50f
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='^The provider sees the correct .* outcome after approval|^Private result respects grant withdrawal|provider form and receipt use one exact approved operation|^A missing sandbox policy' tests/apps_forms.cjs tests/apps_panel.cjs
test -z "$(git status --porcelain)"
