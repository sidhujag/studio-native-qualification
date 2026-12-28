#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = cf5f7ca13316e82a1ebb6e579d58880a104dee37
test "$(git rev-parse 'HEAD^{tree}')" = e9decc4edc0b50e0bd6f2dca265db0f1f88a737a
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Resources|Prepare CPU|CPU preparation|SSH|server report|pairing|retired provider|Retired provider|retired mail|Retired mail|resource selector|Resource selector|server selector|Server selector' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
