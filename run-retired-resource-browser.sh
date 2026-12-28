#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = d9a73b5f0b5f4f96168ad37d67856afa5083f1f1
test "$(git rev-parse 'HEAD^{tree}')" = 2f9b1b98f17d72e133bd2103f6a6a1f2931b1f60
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Resources|Prepare CPU|CPU preparation|SSH|server report|pairing|retired provider|Retired provider|retired mail|Retired mail|resource selector|Resource selector|server selector|Server selector' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
