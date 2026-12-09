#!/usr/bin/env bash
# contact-sheet frames: one per ~2 s
mkdir -p stills
for f in 20 55 100 150 200 245 300 350 410 470 530 590 650 710 770 830 890 950 1010 1070 1130 1190 1250 1310 1370 1430 1490 1550 1610 1670 1730 1790 1850 1910 1970 2030 2090 2150 2210 2270; do echo $f; done > stills/frames.txt
for f in $(cat stills/frames.txt); do npx remotion still PotatoFilm stills/f$(printf %04d $f).jpg --frame=$f --gl=swangle --scale=0.4 --image-format=jpeg --log=error || true; done
