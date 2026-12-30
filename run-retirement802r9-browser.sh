#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = 10f91b0aed8cd000507847ee183267a142f5484c
test "$(git rev-parse 'HEAD^{tree}')" = 64fbdbe69f2042992891895156382cbebced825d
test -z "$(git status --porcelain)"
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if test "$MODE" = webkit; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
pattern=$(node -p 'require(process.env.WORK+"/shard.json").pattern')
expected=$(node -p 'require(process.env.WORK+"/shard.json").expected')
set +e
node --test --test-reporter=tap --test-name-pattern="$pattern" tests/cloud_portal.cjs > "$WORK/browser.log" 2>&1
rc=$?
set -e
# Report exact TAP summary and every failing or explicitly skipped test; keep diagnostics for each failure.
grep -E '^(# (tests|suites|pass|fail|cancelled|skipped|todo|duration_ms)|not ok |ok .*# SKIP)' "$WORK/browser.log" || true
if test "$rc" != 0; then grep -A 35 '^not ok ' "$WORK/browser.log" | head -c 150000 || true; fi
actual=$(awk '/^# tests /{print $3}' "$WORK/browser.log" | tail -1)
echo "BROWSER_SHARD expected=$expected actual=$actual rc=$rc"
if test -z "$actual"; then tail -n 50 "$WORK/browser.log"; fi
test "$actual" = "$expected"
test "$rc" = 0
test -z "$(git status --porcelain)"
