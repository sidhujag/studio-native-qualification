#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = dc8aa4fad79005bda257c9f7ea38eea5a400f5fd
test "$(git rev-parse 'HEAD^{tree}')" = 36e0928e266f2676274a073e23e5759290f235b6
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Edit history · pending earlier version respects' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
