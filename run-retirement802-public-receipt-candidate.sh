#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$EXACT_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$EXACT_TREE"
test -z "$(git status --porcelain)"
git apply --check "$WORK/diagnostic.patch"
git apply "$WORK/diagnostic.patch"
test "$(git diff --name-only)" = portal/public.js
git diff --check
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT diagnostic overlay $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version)"
if test "$EXACT_HEAD" = "29c6341416ff20dee2eb681ec79f7ab801173965"; then pattern='Pass22 (distribution receipt|receipt native motion)|Public receipts ·'; else pattern='Pass22 distribution receipt same clipped Local feed'; fi
node --test --test-reporter=tap --test-name-pattern="$pattern" tests/cloud_portal.cjs
test "$(git diff --name-only)" = portal/public.js
