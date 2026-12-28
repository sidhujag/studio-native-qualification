#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 4f7a25842855b42937cbdedb1fd818ab0a9123c1
test "$(git rev-parse 'HEAD^{tree}')" = 78fd14961fd1e6f6d9624e18b0505ef914ea445c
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
    node --test --test-name-pattern='Team masthead|Participant navigation|Worklog|Shared Links|Find|App chooser|Knowledge' tests/cloud_portal.cjs
    node --test tests/participants.cjs tests/rail_shortcut_text_static.cjs tests/composer_focus_forced_colors_static.cjs
    ;;
  calls)
    node --test --test-name-pattern='Private call interruption' tests/cloud_portal.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
