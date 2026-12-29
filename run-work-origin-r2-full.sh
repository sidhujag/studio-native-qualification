#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = d20ce1530d9481088385fb55c1feb28be54ee4f8
test "$(git rev-parse 'HEAD^{tree}')" = 4a6bca0ebe7cde5cd9b16be7073b23ad0bdd5f86
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Work entry origin|Workspace history · Back and Forward|Work review · contextual return|Unified work · ordinary navigation' tests/apps_find.cjs tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
