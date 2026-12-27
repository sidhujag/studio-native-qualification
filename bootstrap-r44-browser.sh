#!/usr/bin/env bash
set -euo pipefail
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "$(uname -m)" = x86_64
work=/tmp/studio-r44-browser
mkdir -p "$work"
cd "$work"
version=24.24.0
curl --fail --silent --show-error --location "https://nodejs.org/dist/v$version/SHASUMS256.txt" -o SHASUMS256.txt
curl --fail --silent --show-error --location "https://nodejs.org/dist/v$version/node-v$version-linux-x64.tar.xz" -o "node-v$version-linux-x64.tar.xz"
grep "  node-v$version-linux-x64.tar.xz$" SHASUMS256.txt > node.sum
test "$(wc -l < node.sum)" = 1
sha256sum -c node.sum
tar -xf "node-v$version-linux-x64.tar.xz"
export PATH="$work/node-v$version-linux-x64/bin:$PATH"
test "$(node --version)" = "v$version"
mkdir deps
npm install --prefix "$work/deps" --cache "$work/npm-cache" --ignore-scripts --no-audit --no-fund @sparticuz/chromium@152.0.0 playwright-core@1.62.1
git init source
git -C source remote add origin https://github.com/sidhujag/syscoin-education-studio.git
git -C source fetch --no-tags --depth=1 origin c2045bee0b808556327184e13e85c7b7cf9fc62e
git -C source checkout --detach FETCH_HEAD
test "$(git -C source rev-parse HEAD)" = c2045bee0b808556327184e13e85c7b7cf9fc62e
test "$(git -C source rev-parse 'HEAD^{tree}')" = f59c4813657ac550bc57b1d7387b9d1400c463d6
test -z "$(git -C source status --porcelain)"
cp "$1" "$work/run-browser.sh"
chmod 0700 "$HOME"
sudo useradd --create-home --shell /bin/bash studio_r44
sudo chmod 0700 /home/studio_r44
uid=$(id -u studio_r44)
sudo iptables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
sudo ip6tables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
sudo chown -R studio_r44:studio_r44 "$work"
sudo -u studio_r44 env -i HOME=/home/studio_r44 USER=studio_r44 LOGNAME=studio_r44 LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC PATH="$work/node-v$version-linux-x64/bin:/usr/local/bin:/usr/bin:/bin" NODE_PATH="$work/deps/node_modules" WORK="$work" MODE="$2" bash "$work/run-browser.sh"
