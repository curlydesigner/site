#!/usr/bin/env sh
# Build and validate the site for the local /portfolio/ preview.
set -eu

cd "$(dirname "$0")/.."
python3 scripts/build.py --development
python3 scripts/validate.py --development
