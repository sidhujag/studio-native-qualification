#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b482d59704cc0cf276379cc832e11e6dc6c304f9
test "$(git rev-parse 'HEAD^{tree}')" = 9f56889a699ccc4dbd9d8f947d88d28f513f55b1
test "$(git hash-object portal/research.js)" = f5d66a6f97e3b8f71cf8c569fdf2789f2b093951
test "$(git hash-object tests/cloud_portal.cjs)" = b67a36ec53cebb33d1f3fd8b433216ebdcf6d4a9
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BASELINE_EXACT b482d59704cc0cf276379cc832e11e6dc6c304f9 f5d66a6f97e3b8f71cf8c569fdf2789f2b093951"
code=0
node --test --test-name-pattern='Pass60 passive earlier Research card · focus reorder' tests/cloud_portal.cjs || code=$?
echo "BASELINE_FOCUS_RESULT $code"
test -z "$(git status --porcelain)"
cp "$WORK/research-focus-candidate.js" portal/research.js
test "$(git hash-object portal/research.js)" = c7ab4c5c50f93d0d0eed6926b5c8650558616e3a
test "$(git diff --name-only)" = portal/research.js
echo "OVERLAY_FOCUS_EXACT b482d59704cc0cf276379cc832e11e6dc6c304f9 c7ab4c5c50f93d0d0eed6926b5c8650558616e3a"
node --test --test-name-pattern='Pass60 passive earlier Research card · (focus|focus reorder|changed focus) at|Earlier research disclosure ·' tests/cloud_portal.cjs
test "$(git diff --name-only)" = portal/research.js
test "$(git hash-object portal/research.js)" = c7ab4c5c50f93d0d0eed6926b5c8650558616e3a
test "$(git hash-object tests/cloud_portal.cjs)" = b67a36ec53cebb33d1f3fd8b433216ebdcf6d4a9
