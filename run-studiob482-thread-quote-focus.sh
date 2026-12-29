#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b482d59704cc0cf276379cc832e11e6dc6c304f9
test "$(git rev-parse 'HEAD^{tree}')" = 9f56889a699ccc4dbd9d8f947d88d28f513f55b1
test -z "$(git status --porcelain)"
test "$(git hash-object portal/app.js)" = 20915e54d7b8093a791246157cff0c9f831d7888
test "$(git hash-object tests/cloud_portal.cjs)" = b67a36ec53cebb33d1f3fd8b433216ebdcf6d4a9
git apply --check "$WORK/thread-quote-focus.patch"
git apply "$WORK/thread-quote-focus.patch"
test "$(git hash-object portal/app.js)" = 7a5ba827a7ce10c7d2d214493e18843a8d3a665c
test "$(git hash-object portal/chat.js)" = 399a044102bd87eb265f1bc20069c8377fe529fa
test "$(git hash-object tests/cloud_portal.cjs)" = 9aceec389e0e22482d11431338675dbed2c0e867
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Channel thread quote ·|Owner quotes ·|Thread continuity ·|Channel threads ·' tests/cloud_portal.cjs
test "$(git hash-object portal/app.js)" = 7a5ba827a7ce10c7d2d214493e18843a8d3a665c
test "$(git hash-object portal/chat.js)" = 399a044102bd87eb265f1bc20069c8377fe529fa
test "$(git hash-object tests/cloud_portal.cjs)" = 9aceec389e0e22482d11431338675dbed2c0e867
