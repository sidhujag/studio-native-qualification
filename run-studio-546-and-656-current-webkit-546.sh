#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 170af5f94220233089993fd7c46fe685ebfec975
test "$(git rev-parse 'HEAD^{tree}')" = 85015834a385ffab6035421aeed38d4d38b1113b
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Agent2 server edit keyboard save outcome|Maintainability settled server receipt during passive refusal|Agent2 settled server receipt during passive report|Agent2 shared work launcher transition|Agent2 shared work launcher short reader|Agent2 Resources Check access|Agent2 Resources Check continuation|History · exact destination binding survives actor retirement|Shared resources · old owner or expired approval' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
