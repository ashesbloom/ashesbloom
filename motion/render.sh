#!/bin/sh
# Usage: motion/render.sh hero 10   or   motion/render.sh locallens 15   (name, frames a second)
# Needs Node and Pillow.
set -e
cd "$(dirname "$0")"
work=$(mktemp -d)
cp engine.js brain.json "$work"; cp "$1.html" "$work/index.html"
npx hyperframes render "$work" --format png-sequence --fps "$2" --quiet -o "$work/frames"
python3 encode.py "$work/frames" "$1" "$2"
