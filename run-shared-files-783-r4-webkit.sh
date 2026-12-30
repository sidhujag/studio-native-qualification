#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 8739726cecaef89907bfc6ec49efa2b5604c18d0
test "$(git rev-parse 'HEAD^{tree}')" = 3b33676ef9198b25270c5cf9a6697c9b9644b0e4
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Shared Files text reader ·|Shared Files authored lines' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
