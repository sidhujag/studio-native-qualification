#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = fbc8f9b7d02965a1ac1c399a2263e1711a2eeedd
test "$(git rev-parse 'HEAD^{tree}')" = 4c678874dbf69d496f2268674687e38fcada8150
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
 footer) node --test --test-name-pattern='App settings · a late form footer|App settings · a short panel keeps form actions|App settings · reopening after close and withdrawal|App settings · failed access refresh releases the form|Guest mast · brand, sign out and directory survive enlarged type and recovery|App settings · long form' tests/apps_shell.cjs ;;
 profile) node --test --test-name-pattern='Profile actions ·|Profile reading ·|Profile archive · a repeat tap|Work return ·|Team Work · (full history|delayed Back|Back keeps)|Team masthead ·|Task sidebar · Back to Tasks|Pass27 task linkage coarse touch' tests/cloud_portal.cjs ;;
 reader) node --test --test-name-pattern='Team Work · (resize before Next|landscape|Ready jump destination|ready task shortcut|signed long owner|long signed owner)|Team reader · stacking lanes|Team Work · a long department|Thread continuity ·|Wrapped mention ·' tests/cloud_portal.cjs ;;
 photo) node --test --test-name-pattern='Chats profile ·|Owner composer · Preview|Team tasks · (growing a photo|Preview access)|Chats · approving members from Apps|Chats · a changed audience' tests/cloud_portal.cjs ;;
 participants) node --test tests/participants.cjs ;;
 voice) node --test --test-name-pattern='Live call keyboard ·|Independent voice ·|Private call (status|interruption)|Private calls can cross|Owner composer · implicit mention follows native caret' tests/cloud_portal.cjs ;;
 resources) node --test --test-name-pattern='Member retirement ·|Shared resources|Retained provider cleanup|Retired provider|Resources ·' tests/cloud_portal.cjs ;;
 apps) node --test tests/apps_shell.cjs tests/apps_panel.cjs tests/rail_shortcut_text_static.cjs ;;
 team) node --test --test-name-pattern='Team masthead ·|Team Work ·|Team Work board|Team tasks ·|Team contact convergence ·|Team filters ·|Team assignment states ·|Team roster recovery ·|Team interrupted recovery ·|Owner decision reading · (focused control stays visible after a longer|Later stays visible after|keyboard recovery during submission with|denied retry (respects a deliberate wheel|keeps Later in view|when loading fits)|pending focus follows|Space press across|pointer press across|unconfirmed answer describes|recovered load keeps|a refused retry preserves|unresolved answers after a refused edit|two outstanding answers|rate limit after withdrawal)' tests/cloud_portal.cjs ;;
 chat) node --test --test-name-pattern='Channel history ·|Archived thread ·|Linked archive ·|Profile archive ·' tests/cloud_portal.cjs ;;
 media) node --test --test-name-pattern='Agent2 main Shared Media passive|Shared Media ·|Shared Media pager|Knowledge filter (touch|keyboard)' tests/cloud_portal.cjs ;;
 *) exit 2 ;;
esac
test -z "$(git status --porcelain)"
