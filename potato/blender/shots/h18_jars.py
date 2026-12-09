# 54.20-56.40 s: "Земля та же. Вода другая." Two jars of the same soil, then two glasses: cloudy Hamburg, clear Altona.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
N = 66
HH, AL = 0.32, 0.0   # Hamburg on screen-left (world +x), Altona on screen-right
for x, lbl in ((HH, "hamburg"), (AL, "altona")):
    soil_jar((x, -0.55, 0.86), 1.15)
    picture(os.path.join(TEX, lbl + ".png"), (x, -0.08, 0.885), (0.2, 0.062), rot=(math.radians(55), 0, math.radians(180)), name=lbl)
tumbler((HH, -0.25, 0.86), "#7a6526", 0.8, 1.6, name="glass_hh")
tumbler((AL, -0.25, 0.86), "#8fd0ff", 0.8, 1.6, name="glass_al", clear=True)
for i in range(6):
    comma((HH + (i % 3 - 1) * 0.022, -0.25, 0.9 + (i // 3) * 0.05 + 0.02 * (i % 2)), 0.016, i * 1.1, tilt=1.57)
camera([
    (1, (0.16, 1.15, 1.4), (0.16, -0.45, 0.82), 30),   # v6b: tilted down so the labels clear the subtitles
    (28, (0.16, 1.05, 1.36), (0.16, -0.45, 0.82), 30),
    (44, (0.16, 1.2, 1.16), (0.16, -0.22, 0.72), 26),
    (66, (0.16, 1.12, 1.13), (0.16, -0.22, 0.72), 25),
], fstop=4.0)
ink_and_comp()
render(N)
