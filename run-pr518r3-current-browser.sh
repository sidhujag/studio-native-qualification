#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = b482d59704cc0cf276379cc832e11e6dc6c304f9
test "$(git write-tree)" = "$COMPOSITION"
git diff --exit-code
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $COMPOSITION $(node --version) $MODE"
node --test --test-name-pattern='Work sign out|Work renewal|Workspace renewal|Owner mentions ·|Calendar tag|Direct report passive focus|Current report reader|Work passive · exact output text selection|Chats · preserve current discovery intent across resize|Chats · shrinking keeps Tasks|Chats starts with conversations|Owner chats · paging, search, roster and channel switch|Chats history · exact current draft and route stay in place|Chats · resize preserves visible discovery|Chats rail · Retry channels|Chats rail · a new search starts a fresh loading timer' tests/cloud_portal.cjs
node --test --test-name-pattern='Participant channel labels ·|Participant mentions ·' tests/participants.cjs
node --test --test-name-pattern='Shared apps · one channel prefix' tests/apps_shell.cjs
node --test --test-name-pattern='App list keyboard retry|Independent passive Shared app metadata · failed list retry' tests/apps_native_panel.cjs
git diff --exit-code
test "$(git write-tree)" = "$COMPOSITION"
