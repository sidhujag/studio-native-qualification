#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 854552d3bdb34e46b3128188bfe4e3663a45124b
test "$(git rev-parse 'HEAD^{tree}')" = 369e5358ea75251a271788dcff30b32ac67b0fb9
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Research subjects ·|Earlier research amendment ·|Earlier research only ·|Research assignment · review missing terms|Research assignment · amend a held requirement|Research amendment ·' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
