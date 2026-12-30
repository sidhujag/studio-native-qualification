#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$EXACT_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$EXACT_TREE"
test -z "$(git status --porcelain)"
git apply --check "$WORK/diagnostic.patch"
git apply "$WORK/diagnostic.patch"
git apply --check "$WORK/fixture.patch"
git apply "$WORK/fixture.patch"
test "$(git diff --name-only | tr '\n' ' ')" = "portal/knowledge.js tests/cloud_portal.cjs "
git diff --check
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000 STUDIO_STUDY_GEOMETRY=1
echo "BROWSER_EXACT diagnostic overlay $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version)"
if test "$MODE" = webkit; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; fi
node --test --test-reporter=tap --test-name-pattern='Public (guide|note) reading rotation' tests/cloud_portal.cjs
test "$(git diff --name-only | tr '\n' ' ')" = "portal/knowledge.js tests/cloud_portal.cjs "
