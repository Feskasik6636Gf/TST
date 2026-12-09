#!/bin/bash
# render painted textures for Blender: ./tex.sh kind [kind...]  -> public/tex/<kind>/element-*.png (sequence) or public/tex/<kind>.png (still)
cd "$(dirname "$0")"
mkdir -p .tmp; export TEMP="$(pwd)/.tmp" TMP="$(pwd)/.tmp"
BR=${REMOTION_BROWSER:+--browser-executable=$REMOTION_BROWSER}   # optional; by default Remotion uses its own chrome-headless-shell
mkdir -p public/tex
for k in "$@"; do
  case "$k" in
    year|days|chart|board) rm -rf "public/tex/$k"; npx remotion render TexSeq "public/tex/$k" --sequence --image-format=png --props="{\"kind\":\"$k\"}" $BR --concurrency=${CONC:-2} --log=error 2>&1 | grep -v "^\s*at " | tail -2; echo "$k $(ls public/tex/$k | wc -l)";;
    *) npx remotion still TexSeq "public/tex/$k.png" --props="{\"kind\":\"$k\"}" $BR --log=error 2>&1 | grep -v "^\s*at " | tail -2; echo "$k $(ls -la public/tex/$k.png | awk '{print $5}')";;
  esac
done
