#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 257c493de2264230a0e27077594c6bcfc16d32e4
test "$(git rev-parse 'HEAD^{tree}')" = 485ac11ffd60e513ff6ce9ab7f4b59f12b0fa674
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
  focused)
    node --test --test-name-pattern='Live call keyboard|Profile actions · both decisions|Wrapped mention|Work task search · holding|Private profile|Chats profile|Chat Send|Thread mention|Message menu · the first reply|Knowledge · Down' tests/cloud_portal.cjs
    ;;
  participant)
    node --test tests/participants.cjs tests/participant_directory_reader_static.cjs tests/rail_shortcut_text_static.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
