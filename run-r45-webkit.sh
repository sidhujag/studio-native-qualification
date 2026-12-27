#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 9e7bad1ceaa091603c2f0d16359f86feaf69789d
test "$(git rev-parse 'HEAD^{tree}')" = 2f9a2ff3e8ba59126c5887722d14d6d5704cae0d
test -z "$(git status --porcelain)"
node -e 'const {webkit}=require("playwright-core"); (async()=>{const b=await webkit.launch(); console.log("WEBKIT_VERSION",b.version()); await b.close()})()'
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) mode=$MODE"
case "$MODE" in
  profile)
    node --test --test-name-pattern='Profile actions|Chats profile|automatic Profile|Short channel thread.*keyboard focus outline|Chats rail.*Down during search' tests/cloud_portal.cjs
    ;;
  team)
    node --test --test-name-pattern='Shared Links|Team masthead|Worklog|Short channel thread' tests/cloud_portal.cjs
    ;;
  *) exit 2;;
esac
test -z "$(git status --porcelain)"
