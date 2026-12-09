#!/usr/bin/env bash
# usage: render.sh COMP OUT.mp4 [extra args]
COMP=$1; OUT=$2; shift 2
mkdir -p .tmp; export TEMP="$(pwd)/.tmp" TMP="$(pwd)/.tmp"
BR=${REMOTION_BROWSER:+--browser-executable=$REMOTION_BROWSER}   # optional; by default Remotion uses its own chrome-headless-shell
npx remotion render $COMP "$OUT" $BR --gl=angle --concurrency=3 --crf=16 --log=error "$@" 2>&1 | grep -v "^$" | tail -5
