#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
SOURCE="$(cd "${1:?usage: import-baseline.sh SOURCE_CLONE}" && pwd)"
REV=d8372e7a29cc884d357da93febc33d766f8e7728
TREE=81a8e6742dac1901f225321bc8a1b3368141c4e6
test -z "$(git status --porcelain)" || { echo "Target must be clean" >&2; exit 1; }
test ! -e site || { echo "site already exists" >&2; exit 1; }
test "$(git -C "$SOURCE" rev-parse "$REV^{tree}")" = "$TREE"
mkdir site
git -C "$SOURCE" archive "$REV" | tar -x -C site
git add -f site
ACTUAL="$(git write-tree --prefix=site/)"
test "$ACTUAL" = "$TREE" || { echo "Imported tree mismatch; do not commit" >&2; exit 1; }
printf 'Verified staged source tree: %s\n' "$ACTUAL"
