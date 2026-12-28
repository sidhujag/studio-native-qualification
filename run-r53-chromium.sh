#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 38999d0d1c84b196087425034a499556ecce55b9
test "$(git rev-parse 'HEAD^{tree}')" = 06f35d7e2690a7c17cb25929bc92db08943845cb
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
  profile) node --test --test-name-pattern='Profile actions ·|Profile archive · a repeat tap|Work return ·|Team Work · (full history|delayed Back|Back keeps)' tests/cloud_portal.cjs ;;
  reader) node --test --test-name-pattern='Team Work · (resize before Next|landscape)|Team reader · stacking lanes|Team Work · a long department|Thread continuity ·' tests/cloud_portal.cjs ;;
  photo) node --test --test-name-pattern='Chats profile ·|Owner composer · Preview|Team tasks · (growing a photo|Preview access)|Chats · approving members from Apps|Chats · a changed audience' tests/cloud_portal.cjs ;;
  participants) node --test --test-name-pattern='Participant composer · (new post during|prompt actions|last name|Home and End|text zoom|a newly clipped audience|membership|rotation during|a confirmed audience|a held mention)|Participant thread · keep Back|Implicit participant mention ·|A mention follows' tests/participants.cjs ;;
  voice) node --test --test-name-pattern='Live call keyboard ·|Independent voice ·|Private call (status|interruption)|Private calls can cross|Owner composer · implicit mention follows native caret' tests/cloud_portal.cjs ;;
  *) exit 2 ;;
esac
test -z "$(git status --porcelain)"
