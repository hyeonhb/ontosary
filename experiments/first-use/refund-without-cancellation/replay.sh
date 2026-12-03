#!/usr/bin/env bash
# Use a new directory. An existing Vendure git mirror can replace the default remote.
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
mkdir "${1:?usage: replay.sh NEW_DIRECTORY [VENDURE_REMOTE_OR_ABSOLUTE_MIRROR]}"
out=$(cd "$1" && pwd)
source_repo=${2:-https://github.com/vendure-ecommerce/vendure.git}
revision=534e6003534f74761e82de1b8c6061cba89945d1
git init -q "$out/source"
cd "$out/source"
git fetch -q --depth=1 "$source_repo" "$revision"
git checkout -q --detach FETCH_HEAD
npm ci -w @vendure/core -w @vendure/testing -w @vendure/common -w @vendure/job-queue-plugin \
    --include-workspace-root --legacy-peer-deps --no-audit --no-fund
for package in common core testing; do
    npm run build -w "@vendure/$package"
done
node "$study/prepare-ui.cjs"
cp "$study/refund-case.e2e-spec.ts" packages/core/e2e/
cd packages/core
DB=sqljs REFUND_OBSERVATION="$out/observation.json" npm run e2e -- e2e/refund-case.e2e-spec.ts
cmp "$study/observation.json" "$out/observation.json"
