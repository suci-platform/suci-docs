#!/usr/bin/env bash
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved.
# Converts text in the generated SVGs to paths, so they look the same without the fonts installed.
# Run after build_diagrams.py and build_logos.py. Needs Inkscape 1.x with Inter and Noto Sans Devanagari.
set -euo pipefail
cd "$(dirname "$0")/.."
for f in product/images/*.svg brand/proposals/*.svg; do
  inkscape "$f" --export-text-to-path --export-plain-svg --export-filename="$f.tmp.svg" >/dev/null 2>&1
  mv "$f.tmp.svg" "$f"
done
echo "outlined $(ls product/images/*.svg brand/proposals/*.svg | wc -l) files"
