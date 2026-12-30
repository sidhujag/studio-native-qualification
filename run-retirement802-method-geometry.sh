#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$EXACT_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$EXACT_TREE"
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000 STUDIO_PASS34_GEOMETRY=1
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-reporter=tap --test-name-pattern='Pass34 passive method · mixed-language reading directions at 320x(760|220) text=2' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
