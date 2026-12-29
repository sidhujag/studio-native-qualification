#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = f5bf78326a3264cec766b7586294977831ad5195
test "$(git rev-parse 'HEAD^{tree}')" = 2d0f528a47d7debe16dbbe6ba5ee518a4f87d723
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-timeout=120000 --test-name-pattern='Agent2 (shared work launcher|Resources Check|first-run (current founder|founder held reader)|server edit keyboard save outcome|settled server receipt during passive report)|History · exact destination binding|Maintainability settled server receipt during passive refusal' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
