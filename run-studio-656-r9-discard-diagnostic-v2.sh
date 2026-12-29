#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7285684f312f3fd6febcac507bfb59b34fcee4ca
test "$(git rev-parse 'HEAD^{tree}')" = 7ae05dcc6d55665cf36be0f71164a68590b6696e
test -z "$(git status --porcelain)"
echo 'cb52187bb2e77e1e2656f20c08b5bac1e1bce43d1f9e807a6c216370f54daa4a  '"$WORK/discard-diagnostic.cjs" | sha256sum -c -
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
