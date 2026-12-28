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
    node --test --test-name-pattern='Team Work · full history and Back to Team|Team Work · landscape shows the blocker and owner|Team Work · decision, blocker, ownership|Team Work · delayed page failure respects wheel|Team Work · failed poll during page 3|Team Work · Tab to Retry during automatic recovery of page 15|Team Work · resize before Next receives the scroll event' tests/cloud_portal.cjs
    ;;
  participant)
    node --test tests/participants.cjs tests/participant_directory_reader_static.cjs tests/rail_shortcut_text_static.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
