#!/usr/bin/env bash
set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$EXACT_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$EXACT_TREE"
test -z "$(git status --porcelain)"
git apply --check "$WORK/diagnostic.patch"
git apply "$WORK/diagnostic.patch"
git apply --check "$WORK/mixed.patch"
git apply "$WORK/mixed.patch"
git apply --check "$WORK/stable.patch"
git apply "$WORK/stable.patch"
git diff --check
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
if test "$MODE" = webkit; then export NODE_OPTIONS="--require=$WORK/engine.cjs"; fi
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git rev-parse 'HEAD^{tree}') $(node --version) $MODE"
node --test --test-reporter=tap --test-name-pattern='Large replies have a bounded preview|Factual scalar punctuation direction|Scalar result physical alignment|Scalar result exact signed and opaque display|Scalar table wrapped physical line alignment|Scalar table mixed paragraphs' tests/apps_records.cjs
git diff --check
