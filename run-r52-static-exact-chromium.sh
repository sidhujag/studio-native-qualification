#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7dc0549691f9d2d770a0fb928748e6adafa730cc
test "$(git rev-parse 'HEAD^{tree}')" = 4303afeffe1ece9e2ba9e56686c2474a84ba3074
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
STUDIO_PASS53_GEOMETRY=1 node --test --test-name-pattern='Pass53 passive participant page · native current indicator|Rail shortcuts' tests/participants.cjs tests/rail_shortcut_text_static.cjs
test -z "$(git status --porcelain)"
