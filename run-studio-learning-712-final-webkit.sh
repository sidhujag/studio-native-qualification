#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = bf57afed79049972a5c4085909c1c8f78550547b
test "$(git rev-parse 'HEAD^{tree}')" = b168df367eaa7d06e79cab9438e68706ebb958c7
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-concurrency=2 --test-name-pattern='Learning pagination · .*retains a later reader choice|Mention editor · modified vertical arrows|Participant mention editor · modified vertical arrows|Agent0 pressure · Learning failed older-page read|Learning pagination · later visible report anchor' tests/cloud_portal.cjs tests/apps_shell.cjs
test -z "$(git status --porcelain)"
