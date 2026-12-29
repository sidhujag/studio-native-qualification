#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 0b4678fa5e772e853f8c13612658b419c06423cb
test "$(git rev-parse 'HEAD^{tree}')" = 0591d47bf9fa98f5e7c2b4397a09c5c9f732d3de
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Agent2 Task submissions ·|Agent2 Task stream pager ·|Agent2 independent task pager ownership ·|Agent2 Task pager passive changed ownership ·|Agent2 objective report reader ·|Task sidebar · assignments, pages|Task sidebar · succession|Task sidebar · keep reading position|Team task identity ·|Task filters · passive read failure|Team tasks · a work hint during Back to task|Learning exact cost report reader ·|Objective costs ·|Learning · cost per outcome|Learning · viewer never fetches owner data' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
