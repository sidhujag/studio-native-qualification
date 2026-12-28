#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 1ee4c33cec70d478eab7f86dabfd2f99eac0897d
test "$(git rev-parse 'HEAD^{tree}')" = f1076d1e604bfa039906dab34d656422a1d0a0e3
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
 footer) node --test --test-name-pattern='App settings · a late form footer|Guest mast · brand, sign out and directory survive enlarged type and recovery|App settings · long form' tests/apps_shell.cjs ;;
 profile) node --test --test-name-pattern='Profile actions ·|Profile reading ·|Profile archive · a repeat tap|Work return ·|Team Work · (full history|delayed Back|Back keeps)|Team masthead ·|Task sidebar · Back to Tasks|Pass27 task linkage coarse touch' tests/cloud_portal.cjs ;;
 reader) node --test --test-name-pattern='Team Work · (resize before Next|landscape|Ready jump destination|ready task shortcut|signed long owner|long signed owner)|Team reader · stacking lanes|Team Work · a long department|Thread continuity ·|Wrapped mention ·' tests/cloud_portal.cjs ;;
 photo) node --test --test-name-pattern='Chats profile ·|Owner composer · Preview|Team tasks · (growing a photo|Preview access)|Chats · approving members from Apps|Chats · a changed audience' tests/cloud_portal.cjs ;;
 participants) node --test tests/participants.cjs ;;
 voice) node --test --test-name-pattern='Live call keyboard ·|Independent voice ·|Private call (status|interruption)|Private calls can cross|Owner composer · implicit mention follows native caret' tests/cloud_portal.cjs ;;
 resources) node --test --test-name-pattern='Member retirement ·|Shared resources|Retained provider cleanup|Retired provider|Resources ·' tests/cloud_portal.cjs ;;
 apps) node --test tests/apps_shell.cjs tests/apps_panel.cjs tests/rail_shortcut_text_static.cjs ;;
 team) node --test --test-name-pattern='Team masthead ·|Team Work ·|Team Work board|Team contact convergence ·|Team filters ·|Team assignment states ·|Team roster recovery ·|Team interrupted recovery ·' tests/cloud_portal.cjs ;;
 chat) node --test --test-name-pattern='Channel history ·|Archived thread ·|Linked archive ·|Profile archive ·' tests/cloud_portal.cjs ;;
 *) exit 2 ;;
esac
test -z "$(git status --porcelain)"
