#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 93849e94edc81b19242c8acb8a644ce7a0ea0524
test "$(git rev-parse 'HEAD^{tree}')" = f8e5c9be72f3bfde93018588cb5c621f0aa85c6d
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Agent2 shared work launcher transition ·|Agent2 shared work launcher short reader ·|Agent2 Resources Check access ·|Agent2 Resources Check continuation ·|History · exact destination binding survives actor retirement|Shared work ·|Resources shows only the current SSH CPU check|Shared resources · old owner or expired approval|Independent P63 static shared work overview ·' tests/cloud_portal.cjs
test -z "$(git status --porcelain)"
