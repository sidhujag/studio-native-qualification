#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000 NODE_OPTIONS="--require=$WORK/engine.cjs"
for rev in b482d59704cc0cf276379cc832e11e6dc6c304f9 02c1a7dd3163b4fc9d59e5a92984afa962563484 b482d59704cc0cf276379cc832e11e6dc6c304f9 02c1a7dd3163b4fc9d59e5a92984afa962563484; do
 git checkout --detach "$rev"
 test "$(git rev-parse HEAD)" = "$rev"
 test -z "$(git status --porcelain)"
 echo "PAIR_EXACT $rev $(git rev-parse 'HEAD^{tree}')"
 set +e
 node --test --test-name-pattern='^Knowledge paging reader context · 1180 slow stationary$' tests/cloud_portal.cjs
 status=$?
 set -e
 echo "PAIR_STATUS $rev $status"
 test -z "$(git status --porcelain)"
done
