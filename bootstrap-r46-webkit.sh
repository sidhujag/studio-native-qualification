#!/usr/bin/env bash
set -euo pipefail
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "$(uname -m)" = x86_64
work=/tmp/studio-r46-webkit-blob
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
npm install --prefix "$work/deps" --cache "$work/npm-cache" --ignore-scripts --no-audit --no-fund playwright-core@1.62.1
export PLAYWRIGHT_BROWSERS_PATH="$work/browsers"
node "$work/deps/node_modules/playwright-core/cli.js" install --with-deps webkit
git init source
git -C source remote add origin https://github.com/sidhujag/syscoin-education-studio.git
git -C source fetch --no-tags --depth=1 origin 09838686d50c0f6e0adb8244c2d7ee95eac3c98d
git -C source checkout --detach FETCH_HEAD
test "$(git -C source rev-parse HEAD)" = 09838686d50c0f6e0adb8244c2d7ee95eac3c98d
test "$(git -C source rev-parse 'HEAD^{tree}')" = 7fa7afd094e8f53ddec9bafec5014db893be0a43
test -z "$(git -C source status --porcelain)"
git init prior
git -C prior remote add origin https://github.com/sidhujag/syscoin-education-studio.git
git -C prior fetch --no-tags --depth=1 origin 9e7bad1ceaa091603c2f0d16359f86feaf69789d
git -C prior checkout --detach FETCH_HEAD
test "$(git -C prior rev-parse HEAD)" = 9e7bad1ceaa091603c2f0d16359f86feaf69789d
test "$(git -C prior rev-parse 'HEAD^{tree}')" = 2f9a2ff3e8ba59126c5887722d14d6d5704cae0d
test "$(git -C prior rev-parse HEAD:tests/cloud_portal.cjs)" = a47121accd813451d1f2d084079cd7215de3e96e
cp "$1" "$work/run-browser.sh"
cp "$3" "$work/engine.cjs"
chmod 0700 "$HOME"
sudo useradd --create-home --shell /bin/bash studio_r46_webkit
sudo chmod 0700 /home/studio_r46_webkit
uid=$(id -u studio_r46_webkit)
sudo iptables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
sudo ip6tables -I OUTPUT -m owner --uid-owner "$uid" -m addrtype ! --dst-type LOCAL -j REJECT
sudo chown -R studio_r46_webkit:studio_r46_webkit "$work"
sudo -u studio_r46_webkit env -i HOME=/home/studio_r46_webkit USER=studio_r46_webkit LOGNAME=studio_r46_webkit LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC PATH="$work/node-v$version-linux-x64/bin:/usr/local/bin:/usr/bin:/bin" NODE_PATH="$work/deps/node_modules" PLAYWRIGHT_BROWSERS_PATH="$work/browsers" NODE_OPTIONS="--require=$work/engine.cjs" WORK="$work" MODE="$2" bash "$work/run-browser.sh"
