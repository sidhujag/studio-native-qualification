#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
pattern='Pass60 passive earlier Research card · (focus reorder|reorder after reader movement|reorder with partially visible selection)|Email invitation · passive draft keyboard'
fail=0
for sha in b482d59704cc0cf276379cc832e11e6dc6c304f9 293dba858a29ec5a103a11216bf180553351560c; do
  git checkout --detach "$sha"
  test -z "$(git status --porcelain)"
  echo "BROWSER_PAIR_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}')"
  code=0
  node --test --test-name-pattern="$pattern" tests/cloud_portal.cjs || code=$?
  echo "BROWSER_PAIR_RESULT $sha $code"
  if [ "$code" != 0 ]; then fail=1; fi
  test -z "$(git status --porcelain)"
done
exit "$fail"
