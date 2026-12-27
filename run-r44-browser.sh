#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c2045bee0b808556327184e13e85c7b7cf9fc62e
test "$(git rev-parse 'HEAD^{tree}')" = f59c4813657ac550bc57b1d7387b9d1400c463d6
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
  chat)
    node --test --test-name-pattern='Chat Send|Thread mention|Wrapped mention|Channel threads|Short channel thread|Owner composer|Channel history|Compact Chats' tests/cloud_portal.cjs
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
