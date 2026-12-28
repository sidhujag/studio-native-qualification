#!/usr/bin/env bash
set -euo pipefail
# Only run in a disposable GitHub-hosted Ubuntu 24.04 x64 standard runner.
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "$(uname -m)" = x86_64
. /etc/os-release
test "$VERSION_CODENAME" = noble
CI="$PWD"
work=/tmp/studio-ci-r73-history-native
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
git -C source fetch --no-tags --depth=1 origin 610f7aa5826ba19e3efaa0c6380e5f531b8ca1b9
git -C source checkout --detach FETCH_HEAD
test "$(git -C source rev-parse HEAD)" = 610f7aa5826ba19e3efaa0c6380e5f531b8ca1b9
test "$(git -C source rev-parse 'HEAD^{tree}')" = 8287e08a716925c98bd5dcbdc8d57aae48266d50
test -z "$(git -C source status --porcelain)"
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
cp "$CI/expected-r73-native-sorted.json" "$work/expected.json"
cp "$CI/run-r73-history-native.sh" "$work/run-partition.sh"
cp "$CI/history-native-r73.py" "$work/cache-ab.py"
cp "$CI/history-overlay-r73.json" "$work/overlay.json"
cp "$CI/history-impacted-r73.json" "$work/impacted.json"
cp "$CI/history-parity-r73.py" "$work/parity.py"
sudo chown -R studio_qual:studio_qual "$work"
# Run actual database and tests as dedicated ordinary user; no GitHub token or
# repository secret in process environment; all tests receive only allowlist.
sudo -u studio_qual env -i HOME=/home/studio_qual USER=studio_qual LOGNAME=studio_qual LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC PATH="$work/venv/bin:/usr/local/bin:/usr/bin:/bin" CI_WORK="$work" PARTITION="$1" bash "$work/run-partition.sh" || { grep -A18 -B3 -F "deadlock detected" "$work/postgresql.log" || true; exit 1; }
