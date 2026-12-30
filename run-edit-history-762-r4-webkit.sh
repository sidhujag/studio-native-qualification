#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = fbe9a1b7463c08f319cd952ed630043e0f933240
test "$(git rev-parse 'HEAD^{tree}')" = 5791b447229931911e5c393ddf7ddd6fe23fb5c3
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Edit history · pending earlier version respects' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
