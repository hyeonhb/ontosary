#!/bin/sh
# From the Ontosary root, after pnpm build. Writes raw CLI results outside participant inputs.
set -eu
config="$1/packages/excalidraw/tsconfig.json"
out=$2
mkdir -p "$out"
cli() { cmd=$1; shift; node dist/cli/index.js "$cmd" "$config" --typescript-version 4.9.4 "$@"; }
cli scan > "$out/scan.json"
cli concepts --file eraser/index.ts > "$out/scoped.json"
cli concepts --file eraser/index.ts --max-concepts 3 > "$out/prefix.json"
if cli concepts --file eraser/index.ts --function-id '../element/src/collision.ts:5446:intersectElementWithLineSegment' > "$out/over.stdout" 2> "$out/over.json"; then
  echo "Expected an input-limit rejection" >&2
  exit 1
else
  test "$?" -eq 1
fi
test ! -s "$out/over.stdout"
