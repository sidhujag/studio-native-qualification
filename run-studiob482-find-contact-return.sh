#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 3d8af06f160ea7b68ad960307f4d367e6c350715
test "$(git rev-parse 'HEAD^{tree}')" = eb69d1a5633b0afe89721f40f090a89a4ddb9027
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact returns|Independent Find restored contact|Find.*(Message|profile|peer|withdrawn|collision|Back|contact|Contact)|Native Open (ownership|passive authorization|terminal failure)' tests/apps_find.cjs
test -z "$(git status --porcelain)"
