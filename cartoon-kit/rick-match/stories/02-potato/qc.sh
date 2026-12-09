#!/bin/bash
cd "$(dirname "$0")"
declare -A FR=([2]=50 [3]=200 [4]="90,190" [5]=170 [6]=200 [7]=120 [8]=200)
for n in 5 6 8 4 3 7 2; do
  /opt/blender-5.2.5-linux-x64/blender -b -y --factory-startup -P potato.py -- --scene $n --cpu --pct 30 --samples 6 --frames ${FR[$n]} --out dbg/qc/s$n > dbg/qc_s$n.log 2>&1
  echo "s$n done"
done
echo QC_DONE
