#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c472228c79a96fd8d560f2dcfa1f8d92ed8908e9
test "$(git rev-parse 'HEAD^{tree}')" = 27a5a909d083b49bfdff5b182d3e3fe98d978d8f
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
 media) node --test --test-name-pattern='Agent2 main Shared Media passive|Shared Media ·|Shared Media pager|Knowledge filter (touch|keyboard)' tests/cloud_portal.cjs ;;
 photo) node --test --test-name-pattern='^Chats · approving members from Apps keeps a photo without a caption ready to send with a full row at double size$' tests/cloud_portal.cjs ;;
 research) node --test --test-name-pattern='Research editor · complete enlarged text and reachable Cancel|Research ·.*(keyboard reader|reading|scroll)|Calculation ·.*(fixed footer|ordinary)' tests/cloud_portal.cjs ;;
 static) node --test tests/learning_facts_bidi_static.cjs tests/loading_cue_static.cjs tests/rail_shortcut_text_static.cjs ;;
 *) exit 2 ;;
esac
test -z "$(git status --porcelain)"
