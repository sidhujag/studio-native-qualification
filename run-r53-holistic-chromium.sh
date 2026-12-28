#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = f60a92faac5f7fa3f7839724fc18382cd9e312f0
test "$(git rev-parse 'HEAD^{tree}')" = 8c531c041d800019c244da6736b6a8a9580b8d45
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Member retirement ·|Shared resources|Retired provider|Resources ·' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
