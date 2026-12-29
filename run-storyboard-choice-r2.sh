#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 1055412d1177ab194c75c986ef4ab35c1dc8114b
test "$(git rev-parse 'HEAD^{tree}')" = 6451277841d03f069666d38a064206ed4112cef9
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
pattern='Agent2 Storyboard|Agent2 independent Storyboard|Work exact open Project brief reader'
if [ "$MODE" = chromium ]; then pattern='Storyboard|Work exact open Project brief reader'; fi
node --test --test-name-pattern="$pattern" tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
