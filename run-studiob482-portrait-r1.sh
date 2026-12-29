#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = ce13760e4f0dd3fb8e3fc326fe9493abcd49bae6
test "$(git rev-parse 'HEAD^{tree}')" = 1d33b6aaca55c19d787c1cf98905b80a7ec238ff
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='[Pp]ortrait' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
