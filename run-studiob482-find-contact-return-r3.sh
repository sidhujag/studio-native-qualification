#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 165816773848347e652361ebfca8725f3f247dff
test "$(git rev-parse 'HEAD^{tree}')" = 0ed637ec52faade8d6a30f934f79b145355ab070
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact explicit Team departure|Independent Find contact returns|Independent Find restored contact|Find.*(Message|profile|peer|withdrawn|collision|Back|contact|Contact)|Native Open (ownership|passive authorization|terminal failure)' tests/apps_find.cjs
test -z "$(git status --porcelain)"
