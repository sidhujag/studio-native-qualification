from pathlib import Path
import json, subprocess, sys
patch, pairs = map(Path, sys.argv[1:])
def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()
assert git("rev-parse", "HEAD") == "22bf3f642d7290077a47cee844758cbec3e67fa4"
assert git("rev-parse", "HEAD^{tree}") == "2232dd242dca72d0643e1fc3e3004a8186f444df"
assert git("write-tree") == "2232dd242dca72d0643e1fc3e3004a8186f444df"
assert git("status", "--porcelain") == ""
assert git("hash-object", str(patch)) == "79eda37c3efa24ddf575c4c1a319cb934fb643c1"
assert git("hash-object", str(pairs)) == "97cd399a50d889ed0a1434ae0e8a1f334911f678"
subprocess.run(["git", "apply", "--index", str(patch)], check=True)
updates=json.loads(pairs.read_text())
for path,key in [("portal/app.js","app"),("portal/resources.js","resources")]:
    p=Path(path)
    s=p.read_text()
    for before,after in updates[key]:
        assert s.count(before)==1,(path,before)
        s=s.replace(before,after,1)
    p.write_text(s)
p=Path("tests/cloud_portal.cjs")
with p.open("a",encoding="utf-8") as f:
    f.write(updates["fixtureSuffix"])
subprocess.run(["git","add","portal/app.js","portal/resources.js","tests/cloud_portal.cjs"],check=True)
expected={
  "portal/app.js": "914bf44787d7de14b8735a8db703883a31a8af24",
  "tests/cloud_portal.cjs": "40cfac89769e8b3534f7ee06b139b608225f3381",
  "studio/cloud_servers.py": "91dea90e047a63ef3290af28f4646d3552e22c7b",
  "tests/test_server_label_feedback_static.py": "34c310585def5f95ed88f8b9a859df007f5248a5",
  "portal/resources.js": "b3489ecb42aef3ad1feddc65be4a1efcbcc90b84"
}
assert set(git("diff","--cached","--name-only").splitlines())==set(expected)
for path,sha in expected.items():
    assert git("hash-object",path)==sha,(path,git("hash-object",path),sha)
subprocess.run(["git","diff","--quiet"],check=True)
supporting={
  "vercel.json": "973aae0c07c81889adc4e1235eed28a25384c69c",
  "portal/team-board.css": "c8f8e97bbad0b89ade4a69de0df931691fb138a8",
  "portal/app.js": "914bf44787d7de14b8735a8db703883a31a8af24",
  "portal/index.html": "f336054e2167285b3297742cdb55509df429a038",
  "tests/support/draft_reader.cjs": "9fd5c307db3dd488ef291bf9b7ba5d65612d5bc0",
  "portal/style.css": "8b4c36c9441bfd9a7d15718f36e76be28c27e131",
  "portal/ui.js": "959de12d7c0e0b2c83f4106389f0babfb02cd052",
  "portal/team-board.js": "82ea1f7bb632ae9cc7601753950a5389282a2bd9",
  "tests/cloud_portal.cjs": "40cfac89769e8b3534f7ee06b139b608225f3381",
  "portal/inbox.js": "3bd61ba88eadc06c666cbe5dc264ac0f4b1174a2",
  "portal/work.js": "e17c61b7d2c4241140b18727c2b3ac30e345cab1",
  "portal/worklog.js": "818abbb582fb273af447301222d365f53e8639df",
  "portal/storyboard.js": "0ee6bc52e7eab53d654c49e8b2f29acb8cd4ac32",
  "portal/learning.js": "d1aba4fb58d1ed20534186a1aa1fb1464b4c42eb",
  "portal/knowledge.js": "aeec406754238f449e57ef95b2b7a422e7c54f19",
  "portal/participants.js": "04e8492862fe80d32fc3622c130dc05e8a8637e9",
  "tests/participants.cjs": "7351550521e8576265c476c25fecc1e717921814",
  "tests/support/portal_headers.cjs": "c09cd8f4803cfc937df2dee38041bc63ac7f8a26",
  "portal/apps.css": "711434921364d8d957f30d53bc2cd4c8fcfbd141",
  "portal/resources.js": "b3489ecb42aef3ad1feddc65be4a1efcbcc90b84",
  "tests/apps_change_review_static.cjs": "4e8caa841813442454ca3449604fafa969bcc6b6",
  "portal/chat-nav.js": "0ae557d0dcb0de7c81ca244dad080364000c014c",
  "portal/chat.js": "b4ee26b4dd82795e8751df620b1337b3de14f809",
  "portal/portraits.js": "e06a229372ef31c0fd8ea11bd190f0463e50e504",
  "portal/stage.css": "219b32b75508ccf873f2476c0b3f8a3ee794415f",
  "portal/stage.js": "ccedb6f3832037eed04334a5dda96e7df7d29124",
  "tests/stage_reader_keyboard_static.cjs": "ef5a9080e7ec8d3d34d771f01734b54fa78e9bce",
  "portal/apps.js": "676edba18ff0874771bf4c81c3ca875e636389b4",
  "tests/apps_pending_receipt_static.cjs": "2eaaf26a51029a791d8dd9b9890125eeb7073738"
}
for path,sha in supporting.items():
    assert git("hash-object",path)==sha,(path,git("hash-object",path),sha)
print("EXACT_OVERLAY_TREE",git("write-tree"))
