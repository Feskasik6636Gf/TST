#!/bin/bash
cd "$(dirname "$0")"
declare -A FR=([2]=50 [3]=300 [4]=200 [5]=170 [6]=200 [7]=120 [8]=200)
for n in 2 3 4 5 6 7 8; do
  /opt/blender-5.2.5-linux-x64/blender -b -y --factory-startup -P potato.py -- --scene $n --cpu --pct 30 --samples 6 --frames ${FR[$n]} --out dbg/qc/s$n > dbg/qc_s$n.log 2>&1
  echo "s$n done"
done
echo QC_DONE
