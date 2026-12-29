#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = f75d14a95002df64585d0374d17259a69fa84db3
test "$(git rev-parse 'HEAD^{tree}')" = 1ae4d58f5b5aec6ceff2851f48c68a0b92503969
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='^The provider sees the correct .* outcome after approval|^Private result respects grant withdrawal' tests/apps_forms.cjs tests/apps_panel.cjs
test -z "$(git status --porcelain)"
