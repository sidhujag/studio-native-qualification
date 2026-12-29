#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b1db0b88c25b7270d0016f3129d3a132af52bc5f
test "$(git rev-parse 'HEAD^{tree}')" = 891adc08b7042bfdf9726cb05b757ab1300331ee
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact returns|Independent Find restored contact|Find.*(Message|profile|peer|withdrawn|collision|Back|contact|Contact)|Native Open (ownership|passive authorization|terminal failure)' tests/apps_find.cjs
test -z "$(git status --porcelain)"
