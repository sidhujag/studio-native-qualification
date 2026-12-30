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
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000 STUDIO_SHARED_GEOMETRY=1
echo "BROWSER_EXACT diagnostic overlay $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version)"
if test "$MODE" = webkit; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; fi
width=1180; if test "$MODE" = chromium; then width='(320|1180)'; fi
node --test --test-reporter=tap --test-name-pattern="Shared resource keyboard · approval expiry retains safe focus|Shared resource keyboard guard · expiry respects newer|Shared Files detail keyboard · (summary|download) downstream anchor at $width|Shared Files · deliberately (offscreen|clipped) metadata pager does not reveal replacement" tests/cloud_portal.cjs
test "$(git diff --name-only)" = tests/cloud_portal.cjs
