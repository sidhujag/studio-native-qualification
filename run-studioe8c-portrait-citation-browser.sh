#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4d9cee3616a3e879941910f030ead0d0113a4812
test "$(git rev-parse 'HEAD^{tree}')" = 11a7811a3680ebbb0f67163aeeb35619eb7f0530
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Knowledge static citation|Knowledge citation preserves|Knowledge · removed inline reference|Knowledge · a delayed withdrawn reference|Knowledge · second-page source|Knowledge · withdrawn inline source|Knowledge · edit after a citation|Knowledge · fourth-page Source|Slow reads · Knowledge detail' tests/knowledge_citation_unicode_static.cjs tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
