#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 93a4a8d5cda67a7a8ea2dc0e44a2ae40d10020e5
test "$(git rev-parse 'HEAD^{tree}')" = b1c5b597be6c1cb4d887c017051ade503975e2a0
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact explicit Team departure|Find · enlarged reading actions share reachable space|Independent Find contact returns|Independent Find restored contact|Find.*(Message|profile|peer|withdrawn|collision|Back|contact|Contact)|Native Open (ownership|passive authorization|terminal failure)' tests/apps_find.cjs
test -z "$(git status --porcelain)"
