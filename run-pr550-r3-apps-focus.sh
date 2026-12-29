#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 6fa428572bd26fb3f7c61149b27fbb07801b9c93
test "$(git rev-parse 'HEAD^{tree}')" = 88002d3525dabc0d7b0dbf3e1f4dbe23415b7580
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if [ "$MODE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; else export CHROME_PATH="$(node -e 'console.log(require("playwright-core").chromium.executablePath())')"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-name-pattern='Find reference reader ·|Agent2 Find exact reference lifecycle|Find passive author references|Native Open ownership · newer exact docked|Native Open passive authorization · exact newer docked|Native Open terminal failure · passive revision preserves newer|Agent2 Apps pin ·|Narrow pin refresh|Narrow pin navigation|Narrow pin · a partial pointer press|An unrelated catalog refresh does not realign|A catalog refresh preserves the focused pin|Directory has no implied destination|Same-name pins and long installation names|A suffix belongs in the visible pin|Apps dock · a newer chooser' tests/apps_find.cjs tests/apps_shell.cjs
test -z "$(git status --porcelain)"
