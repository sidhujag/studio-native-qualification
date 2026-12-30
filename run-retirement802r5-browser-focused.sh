#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$EXACT_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$EXACT_TREE"
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
case "$GROUP" in
 inbox) pattern='Pass155 passive Inbox · outside focus wheel reader';;
 help) pattern='Resources · passive Help';;
 methods) pattern='Pass34 passive method · mixed-language reading directions';;
 receipt) pattern='Pass22 (distribution receipt|receipt native motion)';;
 knowledge) pattern='Knowledge filter (keyboard|touch)';;
 touch) pattern='Knowledge dock paging transfer · .* touch';;
 *) exit 2;;
esac
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $GROUP"
node --test --test-reporter=tap --test-name-pattern="$pattern" tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
