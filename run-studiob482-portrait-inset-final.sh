#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 1920340ced72e60794ae1ebe01e7b102a9b91aa3
test "$(git rev-parse 'HEAD^{tree}')" = 71a3a63c7206a892cb676f3e0369cd7a8029474e
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Portrait picker · (complete|mounted) focused option' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
