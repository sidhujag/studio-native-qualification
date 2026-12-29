#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = a37f747a2444022f6cdd7f0506ace9771ebc7e1a
test "$(git rev-parse 'HEAD^{tree}')" = d97826346c6c2ccf375e4c19b88e773f5a9af75e
test -z "$(git status --porcelain)"
test "$(git hash-object portal/research.js)" = c7ab4c5c50f93d0d0eed6926b5c8650558616e3a
test "$(git hash-object tests/cloud_portal.cjs)" = b67a36ec53cebb33d1f3fd8b433216ebdcf6d4a9
git apply --check "$WORK/overlay.patch"
git apply "$WORK/overlay.patch"
test "$(git hash-object portal/research.js)" = 603596d3140f08c1bcd8a6b7c2493dd06c00a7ef
test "$(git hash-object tests/cloud_portal.cjs)" = c66c94d0ed144f70869d88a7fd2f77d1f5d9c838
echo 'ca9dc6632c5769b0c6b570df502b0841a4aef42f95ff8f6a255b0a6eea462ed1  /tmp/studio-pr544-r2b-research-focus-browser/fixture.patch' | sha256sum -c -
git apply --check "$WORK/fixture.patch"
git apply "$WORK/fixture.patch"
fixture=$(git hash-object tests/cloud_portal.cjs)
echo "FIXTURE_POST_BLOB=$fixture"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then
 export NODE_OPTIONS="--require=$WORK/engine.cjs"
 pattern='Pass60 passive earlier Research card · (focus|focus reorder|changed focus) at|Earlier research disclosure ·|Research current keyboard action outranks an older text selection'
else
 export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"
 pattern='Pass60 passive earlier Research card ·|Pass18 passive research ·|Earlier research disclosure ·|Research current keyboard action outranks an older text selection'
fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern="$pattern" tests/cloud_portal.cjs
test "$(git diff --name-only | sort | tr '\n' ' ')" = "portal/research.js tests/cloud_portal.cjs "
test "$(git hash-object portal/research.js)" = 603596d3140f08c1bcd8a6b7c2493dd06c00a7ef
test "$(git hash-object tests/cloud_portal.cjs)" = "$fixture"
