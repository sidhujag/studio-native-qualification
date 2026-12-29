#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 546932f5b0728203db37b7a318d05c3b35c5820b
test "$(git rev-parse 'HEAD^{tree}')" = a60e927d3e819fa78a41011505f43a7e670bee8a
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Agent2 (shared work launcher|Resources Check|first-run (current founder|founder held reader)|server edit keyboard save outcome|settled server receipt during passive report)|History · exact destination binding|Maintainability settled server receipt during passive refusal|Independent onboarding pending destination|Independent Work entry origin|Workspace history · Back and Forward|Work review · contextual return|Unified work · ordinary navigation|Team Work.*Back' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
