#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 38593fde427142b04c48141eee33f8934ff61c4b
test "$(git rev-parse 'HEAD^{tree}')" = 896cd670d38e02db9ddab9d75856a5847a8980aa
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
node --test tests/knowledge_summary_bidi_static.cjs tests/knowledge_citation_unicode_static.cjs
test -z "$(git status --porcelain)"
