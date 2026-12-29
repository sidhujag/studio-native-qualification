#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 69e5704b1a8ae30f68a9a9f71ec64ab65e66cf0c
test "$(git rev-parse 'HEAD^{tree}')" = 797488be3c7dfbfd70a31963d11d066c473fc88d
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Work entry origin|Workspace history · Back and Forward|Work review · contextual return|Unified work · ordinary navigation|Independent Find contact|Independent Find restored contact|Find current people.*focused contact reader|Find · enlarged|Team Work · (full history|history keeps|first view)|Team Work.*Back|Channel thread quote|Agent2 Meet retirement reader focus|Agent2 Permission draft stale reader' tests/apps_find.cjs tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
