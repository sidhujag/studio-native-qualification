#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = dce820e95e3cb019be79491d05e9427403a264fc
test "$(git rev-parse 'HEAD^{tree}')" = 61662958cbe040152b6482706b67d4add57a1c58
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
export NODE_OPTIONS="--require=$WORK/engine.cjs"
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Shared renderer accepts|Text-only presentation skips hidden canvas paint|The active line stays visible' tests/call_stage.cjs
test -z "$(git status --porcelain)"
