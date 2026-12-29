#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 667e30310289785f8aa8d713b6a7c3a4583a41d6
test "$(git rev-parse 'HEAD^{tree}')" = 37e4ba542ecce444712ebccc007c43948cc69f4e
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Inbox long row · visible keyboard focus|Pass15 passive Inbox' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
