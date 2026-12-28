#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4f7a25842855b42937cbdedb1fd818ab0a9123c1
test "$(git rev-parse 'HEAD^{tree}')" = 78fd14961fd1e6f6d9624e18b0505ef914ea445c
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Resources|Prepare CPU|CPU preparation|SSH|server report|pairing|retired provider|Retired provider|retired mail|Retired mail|resource selector|Resource selector|server selector|Server selector' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
