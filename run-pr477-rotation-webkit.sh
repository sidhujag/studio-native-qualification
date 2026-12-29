#!/usr/bin/env bash
set -euo pipefail
case "$MODE" in
baseline) EXPECT_HEAD=f49e87cc77f97c9fa073c373d0b5b98e79093df2; EXPECT_TREE=7e70ae1645faff6fb2e461448c4d6b33a2257fe0;;
current) EXPECT_HEAD=bcb9c230243824d5c81ec4f07b1005cf2d6fc3c0; EXPECT_TREE=c5e25cf34c9233602f866d2c454ce82eafa259d6;;
*) exit 2;;
esac
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$EXPECT_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$EXPECT_TREE"
test "$(git rev-parse HEAD:tests/apps_shell.cjs)" = 2f60f5f0a96e3507b4567ae4c050c75a75653156
test "$(git rev-parse HEAD:portal)" = 87b5b5618473d54b096aae05fa32975da01adbb6
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "ROTATION_EXACT $MODE $EXPECT_HEAD $EXPECT_TREE $(node --version)"
set +e
node --test --test-name-pattern='^Shared card · returning after rotation keeps a visible launcher in reach$' tests/apps_shell.cjs
stock=$?
set -e
python3 "$WORK/overlay.py"
test "$(git diff --name-only)" = tests/apps_shell.cjs
node --check tests/apps_shell.cjs
set +e
node --test --test-name-pattern='^Diagnostic · immediate rotation reader preserves exact scroll$' tests/apps_shell.cjs
immediate=$?
node --test --test-name-pattern='^Diagnostic · settled rotation reader preserves exact scroll$' tests/apps_shell.cjs
settled=$?
set -e
echo "ROTATION_RESULT mode=$MODE stock=$stock immediate=$immediate settled=$settled"
test "$stock" = 0 && test "$immediate" = 0 && test "$settled" = 0
