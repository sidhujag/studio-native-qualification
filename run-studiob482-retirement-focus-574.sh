#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = e6f8015bcf49241e5edbbddaf408849b6f62a1b4
test "$(git rev-parse 'HEAD^{tree}')" = ee45a4df42d13f4df465a78bc8b04f8afa2e7a8c
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Agent2 Meet retirement reader focus|Agent2 Permission draft stale reader|Meet.*(visual|retir|profile)|Permission.*(stale|team changed|draft|Refresh)' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
