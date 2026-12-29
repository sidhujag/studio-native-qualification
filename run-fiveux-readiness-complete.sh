#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 1110a3b845e6b7431d4ea4eb6460e2e5c513ade9
test "$(git rev-parse 'HEAD^{tree}')" = 74e080b1a22bc0171c055fcbe2ce32a19e3d9fac
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Work entry origin|Workspace history · Back and Forward|Work review · contextual return|Unified work · ordinary navigation|Independent Find contact|Independent Find restored contact|Find current people.*focused contact reader|Find · enlarged|Team Work · (full history|history keeps|first view)|Team Work.*Back|Channel thread quote|Agent2 Meet retirement reader focus|Agent2 Permission draft stale reader' tests/apps_find.cjs tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
