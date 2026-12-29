#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 50082c2eb79cc163773d44d4da48d94078a995a0
test "$(git rev-parse 'HEAD^{tree}')" = 794d5b8b7842de69025d5a156bb31b7f32875119
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test --test-name-pattern='Independent Work entry origin|Workspace history · Back and Forward|Work review · contextual return|Unified work · ordinary navigation|Opening a Channels bookmark' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
