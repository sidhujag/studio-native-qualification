#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 09838686d50c0f6e0adb8244c2d7ee95eac3c98d
test "$(git rev-parse 'HEAD^{tree}')" = 7fa7afd094e8f53ddec9bafec5014db893be0a43
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
  chat)
    node --test --test-name-pattern='Chat Send|Thread mention|Wrapped mention|Channel threads|Short channel thread|Owner composer|Channel history|Compact Chats|Profile actions|Chats rail|Chats profile|automatic Profile|Message menu' tests/cloud_portal.cjs
    ;;
  team)
    node --test --test-name-pattern='Team masthead|Participant navigation|Worklog|Shared Links|Find|App chooser' tests/cloud_portal.cjs
    node --test tests/participants.cjs tests/rail_shortcut_text_static.cjs
    ;;
  calls)
    node --test --test-name-pattern='Private call interruption' tests/cloud_portal.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
