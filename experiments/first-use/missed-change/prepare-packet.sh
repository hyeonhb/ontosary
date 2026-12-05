#!/usr/bin/env bash
# Operator tool: only the new output directory is handed to a participant.
set -euo pipefail
repo=${1:?usage: prepare-packet.sh EXCALIDRAW_GIT NEW_DIRECTORY}
out=${2:?missing new output directory}
here=$(cd "$(dirname "$0")" && pwd)
first=d3a9c2a195182bf65b526ccb7a19de96f4bdfdb3
mkdir "$out"
mkdir "$out/source"
git -C "$repo" archive "$first" | tar -xf - -C "$out/source"
cp "$here/participant/request.md" "$out/request.md"
