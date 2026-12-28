#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 2dc6457374c84673652e2bc6d6b2189a88fe3cb1
test "$(git rev-parse 'HEAD^{tree}')" = 0eed6a49df4a009fdedc2160a75695df2532ee52
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Member retirement|Profile actions|Participant navigation|Team masthead' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
