#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 306e10550c86d7c3cdf30b31ef7ee0db55e1b699
test "$(git rev-parse 'HEAD^{tree}')" = 18b0540a4cc85a9a850ae64bb3aed89045b8f87b
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Learning observation keyboard · (pending responsive|rotation)' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
