#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 575f908693dea9257eeb454bf78d818e8955c882
test "$(git rev-parse 'HEAD^{tree}')" = a7049a32fc5e3dc86c472adf58d53ef5c91699a0
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Agent2 shared work launcher transition ·|Agent2 shared work launcher short reader ·|Agent2 Resources Check access ·|Agent2 Resources Check continuation ·|History · exact destination binding survives actor retirement|Shared work ·|Resources shows only the current SSH CPU check|Shared resources · old owner or expired approval|Independent P63 static shared work overview ·' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
