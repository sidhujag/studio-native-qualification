#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$EXACT_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$EXACT_TREE"
test -z "$(git status --porcelain)"
git apply --check "$WORK/diagnostic.patch"
git apply "$WORK/diagnostic.patch"
test "$(git diff --name-only)" = tests/cloud_portal.cjs
git diff --check
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000 STUDIO_KNOWLEDGE_GEOMETRY=1
echo "BROWSER_EXACT diagnostic overlay $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version)"
export NODE_OPTIONS="--require=$WORK/engine.cjs"
node --test --test-reporter=tap --test-name-pattern='Knowledge selected reader · (exact alternate result rotation alternate visible to (320|568)|current hidden browser control selected enlarged at (320|568))' tests/cloud_portal.cjs
test "$(git diff --name-only)" = tests/cloud_portal.cjs
