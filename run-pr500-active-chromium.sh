#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c9841c51a66385fe8d04846bc0ca9b75a40d64b1
test "$(git rev-parse 'HEAD^{tree}')" = 38bc5e562cb79fab1fbc9d7dfec5fe1b8dfbaeb3
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Shared Media pager' tests/cloud_portal.cjs
 test -z "$(git status --porcelain)"
