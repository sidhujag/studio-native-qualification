#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 961b6620a3090e616f5cc67a894ddabf60a913b6
test "$(git rev-parse 'HEAD^{tree}')" = 2a762bf52fb73706daa194a44786c010bca4ed2d
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Find contact|Independent Find restored contact|Find.*(reader|contact|Contact|Back|Message|source|profile|collision)|Apps.*(reader|pin|resize|return)' tests/apps_find.cjs tests/apps_shell.cjs
test -z "$(git status --porcelain)"
