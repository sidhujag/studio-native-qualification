#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7285684f312f3fd6febcac507bfb59b34fcee4ca
test "$(git rev-parse 'HEAD^{tree}')" = 7ae05dcc6d55665cf36be0f71164a68590b6696e
test -z "$(git status --porcelain)"
echo '29466d6f216382587b4472db7b57cc15e67e64fe4e9f476e11208120f166ccad  '"$WORK/discard-diagnostic.cjs" | sha256sum -c -
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT_DIAGNOSTIC $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
cp tests/apps_shell.cjs tests/apps_shell_diagnostic.cjs
trap 'rm -f tests/apps_shell_diagnostic.cjs' EXIT
printf '\n' >> tests/apps_shell_diagnostic.cjs
cat "$WORK/discard-diagnostic.cjs" >> tests/apps_shell_diagnostic.cjs
node --test --test-name-pattern='^Agent0 diagnostic · delayed chat replacement' tests/apps_shell_diagnostic.cjs
rm tests/apps_shell_diagnostic.cjs
test -z "$(git status --porcelain)"
