#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = a37f747a2444022f6cdd7f0506ace9771ebc7e1a
test "$(git rev-parse 'HEAD^{tree}')" = d97826346c6c2ccf375e4c19b88e773f5a9af75e
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then
 export NODE_OPTIONS="--require=$WORK/engine.cjs"
 pattern='Pass60 passive earlier Research card · (focus|focus reorder|changed focus) at|Earlier research disclosure ·'
else
 export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"
 pattern='Pass60 passive earlier Research card ·|Pass18 passive research ·|Earlier research disclosure ·'
fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern="$pattern" tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
