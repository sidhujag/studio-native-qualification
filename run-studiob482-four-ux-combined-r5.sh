#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 94c47a42dd09db768632ab88fbc31edd3cd64840
test "$(git rev-parse 'HEAD^{tree}')" = 895cc16a4693754b89c6ab81fe1c1142dbd0a076
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact|Independent Find restored contact|Find current people.*focused contact reader|Find · enlarged|Team Work · (full history|history keeps|first view)|Team Work.*Back|Channel thread quote|Agent2 Meet retirement reader focus|Agent2 Permission draft stale reader' tests/apps_find.cjs tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
