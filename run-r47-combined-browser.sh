#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = d58bd4141294a82827d365ed70aff75b677df4cf
test "$(git rev-parse 'HEAD^{tree}')" = aeb90e4567acd80aad3e0b07cccad1f07f2119a0
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Resources|Prepare CPU|CPU preparation|SSH|server report|pairing|retired provider|Retired provider|retired mail|Retired mail|resource selector|Resource selector|server selector|Server selector|Member retirement|Profile actions|Participant navigation|Team masthead' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
