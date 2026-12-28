#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 70fc677a514bc19c780bf73dee267fa30fba1197
test "$(git rev-parse 'HEAD^{tree}')" = 4c004bbf5e31583a8dd7fc2a7f61f136301204fa
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Resources|Prepare CPU|CPU preparation|SSH|server report|pairing|retired provider|Retired provider|retired mail|Retired mail|resource selector|Resource selector|server selector|Server selector|Member retirement|Profile actions|Participant navigation|Team masthead' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
