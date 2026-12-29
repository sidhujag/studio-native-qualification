#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 7a790c4b680a5ad65bf4c608b5b49d32bced1444
test "$(git rev-parse 'HEAD^{tree}')" = efe109b2905ac7100fe1e0e00531c1d88dd0cf76
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent onboarding pending destination|Goal & invitations|goal.*invitations|Goal.*invitation|Team Work · (full history|history keeps|first view)|Agent2 Permission draft stale reader|Role guidance|Manage work & team' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
