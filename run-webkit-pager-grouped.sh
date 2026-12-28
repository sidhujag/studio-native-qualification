#!/usr/bin/env bash
set -euo pipefail
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
case "$MODE" in
  group3-baseline-first) phases="r44 r45";repeats="1 2 3";pattern='Shared Links · keyboard paging after resize at 320 (Space with refresh|Enter with refresh and remove)';;
  group3-candidate-first) phases="r45 r44";repeats="1 2 3";pattern='Shared Links · keyboard paging after resize at 320 (Space with refresh|Enter with refresh and remove)';;
  full-baseline-first) phases="r44 r45";repeats="1";pattern='Shared Links';;
  full-candidate-first) phases="r45 r44";repeats="1";pattern='Shared Links';;
  *) exit 2;;
esac
fail=0
for repeat in $repeats; do
  for variant in $phases; do
    cd "$WORK/source-$variant"
    case "$variant" in
      r44) expected=c2045bee0b808556327184e13e85c7b7cf9fc62e; tree=f59c4813657ac550bc57b1d7387b9d1400c463d6;;
      r45) expected=9e7bad1ceaa091603c2f0d16359f86feaf69789d; tree=2f9a2ff3e8ba59126c5887722d14d6d5704cae0d;;
    esac
    test "$(git rev-parse HEAD)" = "$expected"
    test "$(git rev-parse 'HEAD^{tree}')" = "$tree"
    test -z "$(git status --porcelain)"
    echo "MATCHED_PAGER_EXACT $MODE repeat=$repeat variant=$variant $expected $tree"
    if node --test --test-name-pattern="$pattern" tests/cloud_portal.cjs; then
      echo "MATCHED_PAGER_RESULT $MODE repeat=$repeat variant=$variant pass"
    else
      echo "MATCHED_PAGER_RESULT $MODE repeat=$repeat variant=$variant fail"
      fail=1
    fi
    test -z "$(git status --porcelain)"
  done
done
exit "$fail"
