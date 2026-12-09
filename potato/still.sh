#!/usr/bin/env bash
# usage: still.sh COMP OUTDIR frame1 frame2 ...
COMP=$1; OUT=$2; shift 2
mkdir -p "$OUT"
BR=${REMOTION_BROWSER:+--browser-executable=$REMOTION_BROWSER}   # optional; by default Remotion uses its own chrome-headless-shell
for f in "$@"; do npx remotion still $COMP "$OUT/$f.jpg" --frame=$f $BR --gl=angle --log=error 2>&1 | grep -v "^$" | tail -3; done
