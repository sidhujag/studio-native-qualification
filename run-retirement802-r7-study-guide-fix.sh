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
test "$(git diff --name-only | tr '\n' ' ')" = "portal/learning.js tests/cloud_portal.cjs "
git diff --check
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000 STUDIO_STUDY_GEOMETRY=1
echo "BROWSER_EXACT diagnostic overlay $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version)"
if test "$MODE" = webkit; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; fi
pattern='Pass59 Study nested editor retirement reader|Public (guide|note) reading rotation'
if test "$MODE" = webkit; then pattern='^(?!Pass59 Study nested editor retirement reader 320 text=.* (clipped|wheel return)$).*(?:Pass59 Study nested editor retirement reader|Public (guide|note) reading rotation)'; fi
node --test --test-reporter=tap --test-name-pattern="$pattern" tests/cloud_portal.cjs
test "$(git diff --name-only | tr '\n' ' ')" = "portal/learning.js tests/cloud_portal.cjs "
