#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
for rev in b482d59704cc0cf276379cc832e11e6dc6c304f9 3d8af06f160ea7b68ad960307f4d367e6c350715 b482d59704cc0cf276379cc832e11e6dc6c304f9 3d8af06f160ea7b68ad960307f4d367e6c350715; do
 git checkout --detach "$rev"
 test "$(git rev-parse HEAD)" = "$rev"
 test -z "$(git status --porcelain)"
 echo "PAIR_EXACT $rev $(git rev-parse 'HEAD^{tree}') $MODE"
 set +e
 node --test --test-name-pattern='Find · enlarged short author contact keeps owned pending and error readable at 320x240|Find current people · focused contact reader after passive collision at (320 clipped|320 newer|1180 clipped)' tests/apps_find.cjs
 status=$?
 set -e
 echo "PAIR_STATUS $rev $status"
 test -z "$(git status --porcelain)"
done
