#!/bin/bash
# render one Blender shot to out/<shot>.mp4, resuming from the first missing frame after a crash (up to 4 attempts):
#   ./rshot.sh h05_munich 141
cd "$(dirname "$0")"
S=$1; N=$2; T="$(pwd)/.tmp/$S"; mkdir -p "$T" public/shots
for attempt in 1 2 3 4; do
  first=""
  for i in $(seq 1 $N); do [ -f "$T/f$(printf %04d $i).png" ] || { first=$i; break; }; done
  [ -z "$first" ] && break
  "${BLENDER:-blender}" -b -P "blender/shots/$S.py" -- "$T/f" anim $first $N > "$T.log" 2>&1
done
n=$(ls "$T" | grep -c "^f[0-9]*\.png$")
if [ "$n" -lt "$N" ]; then echo "$S FAILED $n/$N"; grep -E "Error|Traceback" "$T.log" | grep -v "ModuleNotFound\|strokes set" | head -5; exit 1; fi
ffmpeg -y -loglevel error -framerate 30 -start_number 1 -i "$T/f%04d.png" -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p "public/shots/$S.mp4" && rm -rf "$T" && echo "$S OK $n frames $(du -h public/shots/$S.mp4 | cut -f1)"
