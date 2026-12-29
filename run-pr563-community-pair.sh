#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000 NODE_OPTIONS="--require=$WORK/engine.cjs"
for rev in b482d59704cc0cf276379cc832e11e6dc6c304f9 a1e569b0d27b52674fa9417299f237784e4086f5 b482d59704cc0cf276379cc832e11e6dc6c304f9 a1e569b0d27b52674fa9417299f237784e4086f5; do
 git checkout --detach "$rev"
 test "$(git rev-parse HEAD)" = "$rev"
 test -z "$(git status --porcelain)"
 echo "PAIR_EXACT $rev $(git rev-parse 'HEAD^{tree}')"
 set +e
 node --test --test-name-pattern='Community passive selection · es-zksys reordered retains only exact reading DOM' tests/cloud_portal.cjs
 status=$?
 set -e
 echo "PAIR_STATUS $rev $status"
 test -z "$(git status --porcelain)"
done
