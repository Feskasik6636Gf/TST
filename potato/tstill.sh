#!/bin/bash
# test stills: ./tstill.sh shot frame [frame...] -> proto/test/<shot>_<frame>.png, prints python errors
cd "$(dirname "$0")"
S=$1; shift
mkdir -p .tmp proto/test
for f in "$@"; do
  L=".tmp/$S.still.log"
  "${BLENDER:-blender}" -b -P "blender/shots/$S.py" -- "$(pwd)/proto/test/${S}_" still $f > "$L" 2>&1
  grep -B2 -A6 "^Traceback" "$L" | grep -v "addon_utils\|importlib\|bl_pkg\|_bpy_internal\|frozen\|ModuleNotFound" | head -12
  [ -f "proto/test/${S}_$(printf %04d $f).png" ] && echo "$S $f ok" || echo "$S $f MISSING"
done
