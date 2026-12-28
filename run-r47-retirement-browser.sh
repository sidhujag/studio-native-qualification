#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b6ce2a42f494f041b63b730917fc486d9195913b
test "$(git rev-parse 'HEAD^{tree}')" = 24e7024fcb3f416e5f349f71d973bd3aa96d2a56
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Member retirement|Profile actions|Participant navigation|Team masthead' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
