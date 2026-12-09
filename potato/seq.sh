#!/bin/bash
# render character sequences: ./seq.sh track [track...]   (scale via SCALE env, default 1.5)
cd "$(dirname "$0")"
mkdir -p .tmp; export TEMP="$(pwd)/.tmp" TMP="$(pwd)/.tmp"
BR=${REMOTION_BROWSER:+--browser-executable=$REMOTION_BROWSER}   # optional; by default Remotion uses its own chrome-headless-shell
S=${SCALE:-1.5}
for tr in "$@"; do
  rm -rf "public/seq/$tr"
  npx remotion render CharSeq "public/seq/$tr" --sequence --image-format=png --props="{\"track\":\"$tr\",\"scale\":$S}" $BR --concurrency=${CONC:-4} --log=error 2>&1 | tail -2
  echo "$tr $(ls public/seq/$tr | wc -l)"
done
