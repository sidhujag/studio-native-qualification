#!/usr/bin/env bash
set -euo pipefail
# Only run in a disposable GitHub-hosted Ubuntu 24.04 x64 standard runner.
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "$(uname -m)" = x86_64
. /etc/os-release
test "$VERSION_CODENAME" = noble
CI="$PWD"
work=/tmp/studio-ci-studio0829-native-composition
mkdir -p "$work"
cd "$work"
# Official signed PGDG Ubuntu repository. Do not accept unsigned packages.
sudo install -d /usr/share/postgresql-common/pgdg
curl --fail --silent --show-error --location https://www.postgresql.org/media/keys/ACCC4CF8.asc -o pgdg.asc
fingerprint=$(gpg --batch --show-keys --with-colons pgdg.asc | awk -F: '$1=="fpr"{print $10;exit}')
test "$fingerprint" = B97B0AFCAA1A47F044F244A07FCC7D46ACCC4CF8
sudo install -m 0644 pgdg.asc /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc
echo 'deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt noble-pgdg main' | sudo tee /etc/apt/sources.list.d/studio-pgdg.list >/dev/null
sudo apt-get update
sudo apt-get install -y --no-install-recommends postgresql-common
# The qualification starts its own unprivileged PostgreSQL cluster, not a system cluster.
echo 'create_main_cluster = false' | sudo tee -a /etc/postgresql-common/createcluster.conf >/dev/null
sudo apt-get install -y --no-install-recommends 'postgresql-19=19.0-2.pgdg24.04+1' 'postgresql-client-19=19.0-2.pgdg24.04+1' 'postgresql-19-pgvector=1.0.0-1.pgdg24.04+1'
dpkg-query -W postgresql-19 postgresql-client-19 postgresql-19-pgvector
# uv is pinned to the exact official release used in the cloud recovery.
python3 -m venv uv-bootstrap
echo 'uv==0.13.15 --hash=sha256:58264a947daa2a6da71cd7d63542c0cb3369e70aec905fa13d936d7c67c93b28' > uv-requirement.txt
uv-bootstrap/bin/python -m pip --isolated install --index-url https://pypi.org/simple --no-deps --only-binary :all: --require-hashes -r uv-requirement.txt
UV="$work/uv-bootstrap/bin/uv"
test "$("$UV" --version | awk '{print $2}')" = 0.13.15
export UV_CACHE_DIR="$work/cache" UV_PYTHON_INSTALL_DIR="$work/python"
"$UV" python install 3.14.11
"$UV" venv --python 3.14.11 "$work/venv"
PY="$work/venv/bin/python"
"$UV" pip install --python "$PY" --index-url https://pypi.org/simple --only-binary :all: --no-deps -r "$CI/requirements.txt"
"$UV" pip check --python "$PY"
"$PY" -B -c 'import sys,sqlite3; assert sys.version_info[:3]==(3,14,11); assert hasattr(sqlite3.Connection,"serialize"); print(sys.version,sqlite3.sqlite_version)'
git init source
git -C source remote add origin https://github.com/sidhujag/syscoin-education-studio.git
git -C source fetch --no-tags --depth=200 origin b482d59704cc0cf276379cc832e11e6dc6c304f9 2a9dae74c497dbcd20950739f3a90f213830b3e5 84aa9899eae8cecfd929c8d6774db092dfa31d9e ac0073737648ac69b3032b95b1a712f0a3888704 89be8e70c5251e965a00512e1817b26fa602549c 52d703f4ec19a0c12a05f7d1e11a2ec2164f70fa a3c1cd69d4a380da131b415a8c6b4418444e97e5 be209b4344ed5971d6283ab01236b8fe2f2cce08
git -C source checkout --detach b482d59704cc0cf276379cc832e11e6dc6c304f9
test "$(git -C source rev-parse 'HEAD^{tree}')" = 9f56889a699ccc4dbd9d8f947d88d28f513f55b1
git -C source config user.name Studio-fixture
git -C source config user.email fixture@example.invalid
export GIT_AUTHOR_DATE=2026-12-29T08:30:00Z GIT_COMMITTER_DATE=2026-12-29T08:30:00Z
test "$(git -C source rev-parse '2a9dae74c497dbcd20950739f3a90f213830b3e5^{tree}')" = 2de455b6e7c0899c334481c36a629c1a1774ac56
git -C source merge --no-ff --no-edit 2a9dae74c497dbcd20950739f3a90f213830b3e5
echo "COMPOSED_PR 529 2a9dae74c497dbcd20950739f3a90f213830b3e5 $(git -C source rev-parse HEAD) $(git -C source rev-parse 'HEAD^{tree}')" 
test "$(git -C source rev-parse '84aa9899eae8cecfd929c8d6774db092dfa31d9e^{tree}')" = 7e69715699d766e8893a05bb06cae83444d4e17f
git -C source merge --no-ff --no-edit 84aa9899eae8cecfd929c8d6774db092dfa31d9e
echo "COMPOSED_PR 532 84aa9899eae8cecfd929c8d6774db092dfa31d9e $(git -C source rev-parse HEAD) $(git -C source rev-parse 'HEAD^{tree}')" 
test "$(git -C source rev-parse 'ac0073737648ac69b3032b95b1a712f0a3888704^{tree}')" = c9ce69e744a47f5e8d4fdf147fafe70655c27618
git -C source merge --no-ff --no-edit ac0073737648ac69b3032b95b1a712f0a3888704
echo "COMPOSED_PR 533 ac0073737648ac69b3032b95b1a712f0a3888704 $(git -C source rev-parse HEAD) $(git -C source rev-parse 'HEAD^{tree}')" 
test "$(git -C source rev-parse '89be8e70c5251e965a00512e1817b26fa602549c^{tree}')" = fff15cb4ca971fefcaf36bfae6cd401e3d733e72
git -C source merge --no-ff --no-edit 89be8e70c5251e965a00512e1817b26fa602549c
echo "COMPOSED_PR 534 89be8e70c5251e965a00512e1817b26fa602549c $(git -C source rev-parse HEAD) $(git -C source rev-parse 'HEAD^{tree}')" 
test "$(git -C source rev-parse '52d703f4ec19a0c12a05f7d1e11a2ec2164f70fa^{tree}')" = f6886989d5072c7ae53939128582d3b23b684beb
git -C source merge --no-ff --no-edit 52d703f4ec19a0c12a05f7d1e11a2ec2164f70fa
echo "COMPOSED_PR 535 52d703f4ec19a0c12a05f7d1e11a2ec2164f70fa $(git -C source rev-parse HEAD) $(git -C source rev-parse 'HEAD^{tree}')" 
test "$(git -C source rev-parse 'a3c1cd69d4a380da131b415a8c6b4418444e97e5^{tree}')" = 0af4b63efdb6d84145f2470f377c8fb79f660617
git -C source merge --no-ff --no-edit a3c1cd69d4a380da131b415a8c6b4418444e97e5
echo "COMPOSED_PR 531R3 a3c1cd69d4a380da131b415a8c6b4418444e97e5 $(git -C source rev-parse HEAD) $(git -C source rev-parse 'HEAD^{tree}')" 
test "$(git -C source rev-parse 'be209b4344ed5971d6283ab01236b8fe2f2cce08^{tree}')" = 8576c46a0b24853ab6963a3e1b3c8f2e5f76b8e6
git -C source merge --no-ff --no-edit be209b4344ed5971d6283ab01236b8fe2f2cce08
echo "COMPOSED_PR 536 be209b4344ed5971d6283ab01236b8fe2f2cce08 $(git -C source rev-parse HEAD) $(git -C source rev-parse 'HEAD^{tree}')" 
test -z "$(git -C source status --porcelain)"
composition_head=$(git -C source rev-parse HEAD)
composition_tree=$(git -C source rev-parse 'HEAD^{tree}')
# Dedicated user cannot read the Actions runner's home or token, cannot sudo,
# and its TCP/UDP can reach only this machine. Build/install was completed above.
if test "$1" = live; then
  version=24.24.0
  curl --fail --silent --show-error --location "https://nodejs.org/dist/v$version/SHASUMS256.txt" -o SHASUMS256.txt
  curl --fail --silent --show-error --location "https://nodejs.org/dist/v$version/node-v$version-linux-x64.tar.xz" -o "node-v$version-linux-x64.tar.xz"
  grep "  node-v$version-linux-x64.tar.xz$" SHASUMS256.txt > node.sum
  test "$(wc -l < node.sum)" = 1
  sha256sum -c node.sum
  tar -xf "node-v$version-linux-x64.tar.xz"
  export PATH="$work/node-v$version-linux-x64/bin:$PATH"
  ln -s "$work/node-v$version-linux-x64/bin/node" "$work/venv/bin/node"
  npm install --prefix "$work/deps" --cache "$work/npm-cache" --ignore-scripts --no-audit --no-fund @sparticuz/chromium@152.0.0 playwright-core@1.62.1
fi
chmod 0700 "$HOME"
sudo useradd --create-home --shell /bin/bash studio_qual
sudo chmod 0700 /home/studio_qual
uid=$(id -u studio_qual)
sudo iptables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
sudo ip6tables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
cp "$CI/qualify-studio0829-native-composition.py" "$work/qualify.py"
cp "$CI/expected-studio0829-native-composition.json" "$work/expected.json"
python3 - "$work/expected.json" "$composition_head" "$composition_tree" <<'PY'
import json,sys
p,h,t=sys.argv[1:];d=json.load(open(p));d.update(head=h,tree=t);open(p,"w").write(json.dumps(d))
PY
cp "$CI/run-partition.sh" "$work/"
sudo chown -R studio_qual:studio_qual "$work"
# Run actual database and tests as dedicated ordinary user; no GitHub token or
# repository secret in process environment; all tests receive only allowlist.
sudo -u studio_qual env -i HOME=/home/studio_qual USER=studio_qual LOGNAME=studio_qual LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC PATH="$work/venv/bin:/usr/local/bin:/usr/bin:/bin" CI_WORK="$work" PARTITION="$1" bash "$work/run-partition.sh"
