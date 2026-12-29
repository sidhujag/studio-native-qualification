#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b482d59704cc0cf276379cc832e11e6dc6c304f9
test "$(git rev-parse 'HEAD^{tree}')" = 9f56889a699ccc4dbd9d8f947d88d28f513f55b1
test -z "$(git status --porcelain)"
test "$(git hash-object portal/app.js)" = 20915e54d7b8093a791246157cff0c9f831d7888
test "$(git hash-object portal/team-board.css)" = 12999d4d42fd1d2619da153271844db1425e8733
test "$(git hash-object portal/team-board.js)" = 8b61430804d0a462517b4ab9f900306d1d8b0302
test "$(git hash-object tests/cloud_portal.cjs)" = b67a36ec53cebb33d1f3fd8b433216ebdcf6d4a9
git apply --check "$WORK/mobile-history.patch"
git apply "$WORK/mobile-history.patch"
test "$(git hash-object portal/app.js)" = d23d8887e683ca7440e93bc0bca5e622598214b4
test "$(git hash-object portal/team-board.css)" = febce095f293b57855b9a74f8cfb5c021748c578
test "$(git hash-object portal/team-board.js)" = 8626ff9f5214ddcfa7498cdb68685f4f6ff8849c
test "$(git hash-object tests/cloud_portal.cjs)" = 8312be3cb6a39cf8ece912102db512d1b7eeec87
echo "EXACT_HISTORY_OVERLAY b482d59704cc0cf276379cc832e11e6dc6c304f9 d23d8887e683ca7440e93bc0bca5e622598214b4 febce095f293b57855b9a74f8cfb5c021748c578 8626ff9f5214ddcfa7498cdb68685f4f6ff8849c 8312be3cb6a39cf8ece912102db512d1b7eeec87 $MODE"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Team Work · full history|Team Work · delayed Back|Team Work · Back keeps its focus|Team Work · decision, blocker, ownership and task in the first view|Team Work · a short touch tablet|Team Work · a long department leaves|Team Work · a wrapping account|Team Work · the blocked owner, Review|Team Work · real touch hit area for the Work tab and goal|Team Work · paused sharing keeps Settings tappable|Team Work · decisions, two-digit counts and departments|Team Work · enlarged multilingual names, goals|Team Work · enlarged coordinator and member activity|Team Work · trusted taps stay on the selected tab and the goal|Team Work · compact search|Team Work · short department labels|Team Work · paused Settings keeps keyboard focus' tests/cloud_portal.cjs
test "$(git hash-object portal/app.js)" = d23d8887e683ca7440e93bc0bca5e622598214b4
test "$(git hash-object portal/team-board.css)" = febce095f293b57855b9a74f8cfb5c021748c578
test "$(git hash-object portal/team-board.js)" = 8626ff9f5214ddcfa7498cdb68685f4f6ff8849c
test "$(git hash-object tests/cloud_portal.cjs)" = 8312be3cb6a39cf8ece912102db512d1b7eeec87
