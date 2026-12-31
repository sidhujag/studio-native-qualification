set -euo pipefail
cd "$WORK/source"
test "$(git rev-parse HEAD)" = "$STUDIO_QUAL_HEAD"
test "$(git hash-object '.vercelignore')" = '47c382feba29378b9fa74fd5dc749078ce55c259'
test "$(git hash-object 'portal/apps.js')" = '7cc82c70ccceced53ecb3b49f762d95956e9233f'
test "$(git hash-object 'portal/app.js')" = 'f4d1ddab62f06c2407eb01d73d7a9f9e4f438eb7'
test "$(git hash-object 'tests/apps_cancel_status_static.cjs')" = 'a059eb345508f6a2924b84f6fe1f35e9a84d51e7'
test "$(git hash-object 'tests/filter_horizontal_reader_static.cjs')" = '28ce3ca82b25f1f6b4fb47ac6456f159262c0756'
test "$(git hash-object 'tests/settings_disclosure_touch_static.cjs')" = '88fc63d9e293f95404ef89cd80c0b7430d58a8de'
test "$(git hash-object 'portal/apps.css')" = '2fa0b55176ea32b06ec0250ae33370b1cd05db1a'
test "$(git hash-object 'portal/index.html')" = 'f336054e2167285b3297742cdb55509df429a038'
test "$(git hash-object 'portal/style.css')" = '8b4c36c9441bfd9a7d15718f36e76be28c27e131'
test "$(git hash-object 'portal/ui.js')" = 'ca9b9810ec544dfab892c13c556058cf70d10e40'
test "$(git hash-object 'tests/cloud_portal.cjs')" = '269df0df935020f79f207ae83a74d594a2c38469'
test "$(git hash-object 'tests/apps_panel.cjs')" = 'aa6b71c381fe4b02b1d28bfb8361961a00b9fb4f'
test "$(git hash-object 'tests/apps_pending_receipt_static.cjs')" = '2eaaf26a51029a791d8dd9b9890125eeb7073738'
test "$(git hash-object 'tests/support/portal_headers.cjs')" = 'c09cd8f4803cfc937df2dee38041bc63ac7f8a26'
test "$(git hash-object 'vercel.json')" = '973aae0c07c81889adc4e1235eed28a25384c69c'
test "$(git hash-object 'portal/team-board.css')" = 'c8f8e97bbad0b89ade4a69de0df931691fb138a8'
test "$(git hash-object 'tests/support/draft_reader.cjs')" = '9fd5c307db3dd488ef291bf9b7ba5d65612d5bc0'
test "$(git hash-object 'portal/team-board.js')" = '82ea1f7bb632ae9cc7601753950a5389282a2bd9'
test "$(git hash-object 'portal/inbox.js')" = '3bd61ba88eadc06c666cbe5dc264ac0f4b1174a2'
test "$(git hash-object 'portal/work.js')" = 'e17c61b7d2c4241140b18727c2b3ac30e345cab1'
test "$(git hash-object 'portal/worklog.js')" = '818abbb582fb273af447301222d365f53e8639df'
test "$(git hash-object 'portal/storyboard.js')" = '0ee6bc52e7eab53d654c49e8b2f29acb8cd4ac32'
test "$(git hash-object 'portal/learning.js')" = 'bc85cd4e9ed1ae7a6f47f98d477e8286a195ffdc'
test "$(git hash-object 'portal/knowledge.js')" = 'aeec406754238f449e57ef95b2b7a422e7c54f19'
test "$(git hash-object 'portal/participants.js')" = '04e8492862fe80d32fc3622c130dc05e8a8637e9'
test "$(git hash-object 'tests/participants.cjs')" = '7351550521e8576265c476c25fecc1e717921814'
test "$(git hash-object 'portal/resources.js')" = '4bf7a0128a8b2f84605983b068ed8aa20cfc16bc'
test "$(git hash-object 'tests/apps_change_review_static.cjs')" = '4e8caa841813442454ca3449604fafa969bcc6b6'
test "$(git hash-object 'portal/chat-nav.js')" = '0ae557d0dcb0de7c81ca244dad080364000c014c'
test "$(git hash-object 'portal/chat.js')" = 'b4ee26b4dd82795e8751df620b1337b3de14f809'
test "$(git hash-object 'portal/portraits.js')" = 'e06a229372ef31c0fd8ea11bd190f0463e50e504'
test "$(git hash-object 'portal/stage.css')" = '219b32b75508ccf873f2476c0b3f8a3ee794415f'
test "$(git hash-object 'portal/stage.js')" = 'ccedb6f3832037eed04334a5dda96e7df7d29124'
test "$(git hash-object 'tests/stage_reader_keyboard_static.cjs')" = 'ef5a9080e7ec8d3d34d771f01734b54fa78e9bce'
test "$(git rev-parse 'HEAD^{tree}')" = "$STUDIO_QUAL_TREE"
test "$(git write-tree)" = 'f3b6e6439c5f90d47814d235b82385698cb6caee'
git diff --quiet
test -z "$(git ls-files --others --exclude-standard)"
if [ "$ENGINE" = webkit ]; then
  export NODE_OPTIONS="--require=$WORK/engine.cjs"
else
  export CHROME_PATH=$(node -p 'require("playwright-core").chromium.executablePath()')
  test -x "$CHROME_PATH"
fi
export STUDIO_PORTAL_SETUP_TIMEOUT_MS=60000
echo "BROWSER_EXACT $(git rev-parse HEAD) $(git write-tree) $(node --version) $ENGINE"
node -e '(async()=>{const {webkit,chromium}=require("playwright-core");const engine=process.env.ENGINE;const b=await (engine==="webkit"?webkit:chromium).launch();try{if(engine==="webkit"&&!b.version().startsWith("26.5"))throw Error("Unexpected browser "+b.version());console.log("NATIVE_"+engine.toUpperCase()+" "+b.version());}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})'
# Strict per-group execution; retain every actual result even if an
# adjacent group is red. Never count an unsupported skip as a pass.
failed=0
run_group() {
  local label="$1" count="$2" pattern="$3" file="$4" log="$WORK/$1.tap"
  echo "BROWSER_GROUP_START $ENGINE $label $count"
  if node --test --test-reporter=tap --test-name-pattern="$pattern" "$file" | tee "$log" &&
    grep -Fx "# tests $count" "$log" &&
    grep -Fx "# pass $count" "$log" &&
    grep -Fx "# fail 0" "$log" &&
    grep -Fx "# cancelled 0" "$log" &&
    grep -Fx "# skipped 0" "$log" &&
    grep -Fx "# todo 0" "$log"; then
    echo "BROWSER_GROUP_PASS $ENGINE $label $count"
  else
    echo "BROWSER_GROUP_FAIL $ENGINE $label"; failed=1
  fi
}
case "$LANE" in
  cancel-static)
    if [ "$ENGINE" = webkit ]; then unset NODE_OPTIONS; export STUDIO_STATIC_WEBKIT=1; fi
    run_group cancel 6 '^Detached unconfirmed cancellation status ' tests/apps_cancel_status_static.cjs
    if [ "$ENGINE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/direct.cjs"; fi
    run_group pending 16 '^Pending receipt recovery reader ' tests/apps_pending_receipt_static.cjs
    ;;
  cancel-mounted)
    if [ "$ENGINE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/direct.cjs"; fi
    run_group failure 2 '^Short failed action keeps the receipt reachable by ' tests/apps_panel.cjs
    run_group late 1 '^A late unconfirmed receipt does not move focus out of chat$' tests/apps_panel.cjs
    ;;
  filter-static)
    if [ "$ENGINE" = webkit ]; then export NODE_OPTIONS="--require=$WORK/direct.cjs"; fi
    run_group horizontal 8 '^Horizontal reader owns ' tests/filter_horizontal_reader_static.cjs
    ;;
  filter-mounted)
    run_group rotation 6 '^Team filters · exact focus after short rotation ' tests/cloud_portal.cjs
    run_group directory 1 '^Team filters · preserve department, focus and working scope across a resize and roster changes$' tests/cloud_portal.cjs
    run_group removal 2 '^Team directory passive focus · removed department filter returns visible Everyone at ' tests/cloud_portal.cjs
    ;;
  settings)
    if [ "$ENGINE" = webkit ]; then unset NODE_OPTIONS; export STUDIO_STATIC_WEBKIT=1; fi
    run_group disclosure 14 '.*' tests/settings_disclosure_touch_static.cjs
    ;;
  quote)
    run_group quote_focus 12 '^Owner quoted post focus · ' tests/cloud_portal.cjs
    run_group quote_identity 10 '^Owner transcript quote (identity · |exact accessible destination )' tests/cloud_portal.cjs
    run_group quote_hold 6 '^Quoted message hold · preserve current owner intent ' tests/cloud_portal.cjs
    run_group correction 16 '^Correction navigation focus ownership · ' tests/cloud_portal.cjs
    ;;
  dismiss)
    run_group dismiss_focus 10 '^Parked draft dismissal (owns neutral reader · |preserves deliberate reader scroll at )' tests/cloud_portal.cjs
    run_group parked_attachment 12 '^(Pass36 parked photo copies retain distinct recovery identity at |Parked attachment labels retain the active projection · )' tests/cloud_portal.cjs
    run_group refused 2 '^Owner composer · clear a refused draft and preserve an unknown delivery at ' tests/cloud_portal.cjs
    ;;
  inventory)
    # No application build or deployment: compare exact Git ignore behavior
    # against checkout inventory using isolated plain Git repositories.
    before=002f6d07ff54036f13d37c49c6a4a0386eb4b3bc
    git ls-tree -r --name-only -z "$before" >"$WORK/prior-paths"
    git ls-tree -r --name-only -z HEAD >"$WORK/current-paths"
    git show "$before:.vercelignore" >"$WORK/prior-ignore"
    mkdir "$WORK/ignore-prior" "$WORK/ignore-current"
    git -C "$WORK/ignore-prior" init -q
    git -C "$WORK/ignore-current" init -q
    cp "$WORK/prior-ignore" "$WORK/ignore-prior/.gitignore"
    cp .vercelignore "$WORK/ignore-current/.gitignore"
    git -C "$WORK/ignore-prior" -c core.excludesFile=/dev/null check-ignore --no-index -z --stdin <"$WORK/prior-paths" >"$WORK/prior-ignored"
    git -C "$WORK/ignore-current" -c core.excludesFile=/dev/null check-ignore --no-index -z --stdin <"$WORK/prior-paths" >"$WORK/current-ignored"
    cmp "$WORK/prior-ignored" "$WORK/current-ignored"
    python3 - "$WORK" <<'PY'
import sys
from pathlib import Path
w=Path(sys.argv[1])
paths=set((w/'prior-paths').read_bytes().split(b'\0'))-{b''}
ignored=set((w/'prior-ignored').read_bytes().split(b'\0'))-{b''}
assert len(paths)==1563 and len(ignored)==1175 and len(paths-ignored)==388,(len(paths),len(ignored),len(paths-ignored))
assert ignored<=paths
current=set((w/'current-paths').read_bytes().split(b'\0'))-{b''}
assert current-paths=={b'tests/apps_cancel_status_static.cjs',b'tests/filter_horizontal_reader_static.cjs'} and not paths-current
print('INVENTORY_PARITY 1563 original paths, 388 kept, 1175 ignored, only two new static fixtures')
PY
    ;;
  *) exit 2;;
esac
test "$failed" = 0
test "$(git rev-parse HEAD)" = "$STUDIO_QUAL_HEAD"
test "$(git rev-parse 'HEAD^{tree}')" = "$STUDIO_QUAL_TREE"
test "$(git write-tree)" = 'f3b6e6439c5f90d47814d235b82385698cb6caee'
git diff --quiet
test -z "$(git ls-files --others --exclude-standard)"
