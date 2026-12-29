#!/usr/bin/env bash
set -euo pipefail
# Only run in a disposable GitHub-hosted Ubuntu 24.04 x64 standard runner.
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "$(uname -m)" = x86_64
. /etc/os-release
test "$VERSION_CODENAME" = noble
CI="$PWD"
work=/tmp/studio-ci-studiob482-local-recall-batch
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
git -C source fetch --no-tags --depth=1 origin b482d59704cc0cf276379cc832e11e6dc6c304f9
git -C source checkout --detach FETCH_HEAD
test "$(git -C source rev-parse HEAD)" = b482d59704cc0cf276379cc832e11e6dc6c304f9
test "$(git -C source rev-parse 'HEAD^{tree}')" = 9f56889a699ccc4dbd9d8f947d88d28f513f55b1
test -z "$(git -C source status --porcelain)"
# Dedicated user cannot read the Actions runner's home or token, cannot sudo,
# and its TCP/UDP can reach only this machine. Build/install was completed above.
chmod 0700 "$HOME"
sudo useradd --create-home --shell /bin/bash studio_qual
sudo chmod 0700 /home/studio_qual
uid=$(id -u studio_qual)
sudo iptables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
sudo ip6tables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
cp "$CI/qualify-studiob482-local-recall-batch.py" "$work/qualify.py"
cp "$CI/expected-studiob482-local-recall-batch.json" "$work/expected.json"
cp "$CI/recall-batch-agent_recall.py" "$work/candidate-recall.py"
cp "$CI/recall-batch-test_agent_recall.py" "$work/candidate-test.py"
cp "$CI/run-partition.sh" "$work/"
sudo chown -R studio_qual:studio_qual "$work"
# Run actual database and tests as dedicated ordinary user; no GitHub token or
# repository secret in process environment; all tests receive only allowlist.
sudo -u studio_qual env -i HOME=/home/studio_qual USER=studio_qual LOGNAME=studio_qual LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC PATH="$work/venv/bin:/usr/local/bin:/usr/bin:/bin" CI_WORK="$work" PARTITION="$1" bash "$work/run-partition.sh"
