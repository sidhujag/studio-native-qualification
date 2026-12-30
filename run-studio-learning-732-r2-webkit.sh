#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 3908fc1d9c91e66a5dd253c0523e8907990b6532
test "$(git rev-parse 'HEAD^{tree}')" = b959d1a439d166d72c3db0a1f8dba849c75f6b57
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Learning observation save retains only|Learning unchanged study · preserve exact visible passage|Learning observation keyboard · (pending responsive|rotation)' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
