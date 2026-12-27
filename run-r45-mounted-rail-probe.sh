#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 9e7bad1ceaa091603c2f0d16359f86feaf69789d
test "$(git rev-parse 'HEAD^{tree}')" = 2f9a2ff3e8ba59126c5887722d14d6d5704cae0d
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
node --test --test-name-pattern='Team tasks|Chats header|Participant composer' tests/cloud_portal.cjs
cp tests/cloud_portal.cjs tests/agent0-r45-mounted-probe.cjs
trap 'rm -f tests/agent0-r45-mounted-probe.cjs' EXIT
cat "$WORK/probe.cjs" >> tests/agent0-r45-mounted-probe.cjs
node --test --test-name-pattern='Agent0 initialized linked task' tests/agent0-r45-mounted-probe.cjs
rm tests/agent0-r45-mounted-probe.cjs
trap - EXIT
test -z "$(git status --porcelain)"
