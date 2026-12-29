#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = a8e3bd1b676815b57b176ac97fea043b3b8539b0
test "$(git rev-parse 'HEAD^{tree}')" = 7b31df78e839563e577cc28fa7018f6219de7ad5
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact explicit Team departure|Find · enlarged reading|Independent Find contact returns|Independent Find restored contact|Find.*(Message|profile|peer|withdrawn|collision|Back|contact|Contact)|Native Open (ownership|passive authorization|terminal failure)' tests/apps_find.cjs
test -z "$(git status --porcelain)"
