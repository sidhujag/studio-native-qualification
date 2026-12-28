#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 09838686d50c0f6e0adb8244c2d7ee95eac3c98d
test "$(git rev-parse 'HEAD^{tree}')" = 7fa7afd094e8f53ddec9bafec5014db893be0a43
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
test "$(sha256sum "$WORK/participants-ink.cjs" | cut -d' ' -f1)" = d5cdba47ef090cf2c538ec123cc993241385f40289d5f935df03ffb6e8d2781f
test ! -e tests/agent0-ink-probe.cjs
cp "$WORK/participants-ink.cjs" tests/agent0-ink-probe.cjs
trap 'rm -f tests/agent0-ink-probe.cjs' EXIT
node --test --test-name-pattern='last name keeps its accents in the thread' tests/agent0-ink-probe.cjs
rm tests/agent0-ink-probe.cjs
trap - EXIT
test -z "$(git status --porcelain)"
