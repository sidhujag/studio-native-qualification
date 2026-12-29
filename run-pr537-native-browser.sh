#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 293dba858a29ec5a103a11216bf180553351560c
test "$(git rev-parse 'HEAD^{tree}')" = 0a90981508056c20ed9314d3e42ef14cf0f841a5
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Agent2 Settings · read-only invitation receipt|Agent2 Research passive registry reader|Pass18 passive research ·|Pass60 passive earlier Research card ·|Earlier research disclosure ·|Email invitation · delivery pulse|Email invitation · background pulse|Email invitation · passive draft keyboard|Email invitation · proof, failure, expiry and terminal status controls|Email invitation · reissue and revoke pin|Email invitation · a late response' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
