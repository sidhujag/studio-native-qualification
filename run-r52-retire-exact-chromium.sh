#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = c4dc3ead99bd9e3d10fbd767b3f209ef6146725f
test "$(git rev-parse 'HEAD^{tree}')" = 1cf5bd4cc105408afedcf89b1535455c6d6316e1
test -z "$(git status --porcelain)"
export CHROME_PATH="$(node -e 'const m=require("@sparticuz/chromium"); (m.default||m).executablePath().then(console.log)')"
"$CHROME_PATH" --version
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
  focused)
    node --test --test-name-pattern='Member retirement ·|Fresh Resources offers shared hosts|Retained rental flags|Retained provider cleanup|Departments · custom display labels|Resources shows only the current SSH CPU check|Team Work ·|Workspace hierarchy ·|Workspace history ·|Shared goal · current saved goal|Work controls · same Back' tests/cloud_portal.cjs
    ;;
  participant)
    node --test tests/participants.cjs tests/participant_directory_reader_static.cjs tests/rail_shortcut_text_static.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
