#!/bin/bash
# render a list of shots in sequence: ./queue.sh "h03_koch 63" "h07_soda 69" ...
cd "$(dirname "$0")"
for a in "$@"; do ./rshot.sh $a; done
