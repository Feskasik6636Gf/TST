# 42.70-45.10 s Berlin: "А люди Коха заявили: их холера была слабой." One holds the weak tube, both shrug.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
PAL_OVERRIDE = dict(wall_a="#3a6f8a", wall_b="#d6e6e4", rug_a="#2f5a7a", rug_b="#d9c98a", wain="#6a3a2a", curtain="#9a2f34")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
boxo((2.1, 0.05, 0.7), (-0.6, -3.94, 3.72), flat("#1f2a33", 0.6), bevel=0.01)   # v6b: two lines, left of the lamp (its glow ate "БЕРЛИН")   # v6: Berlin, not Munich: the institute's sign
text3d("ИНСТИТУТ КОХА\nБЕРЛИН", (-0.6, -3.905, 3.74), 0.22, "#f2e6c8", depth=0.01, name="kochsign")
for x_ in (-3.2, 3.4):   # microbe posters instead of the Munich pictures
    boxo((0.62, 0.03, 0.8), (x_, -3.91, 2.95), flat("#efe6cf", 0.7)); comma((x_, -3.88, 3.0), 0.12, 0.4, color="#2f9ca2", emit=0.3, tilt=1.57)
N = 72
seqcard("h14_kA", (0.15, 0.55, 0.012), 1.82, N)
seqcard("h14_kB", (0.95, 0.4, 0.012), 1.8, N)
camera([
    (1, (0.55, 3.6, 1.4), (0.42, 0.5, 1.25), 24),
    (72, (0.5, 3.3, 1.32), (0.42, 0.5, 1.3), 24),
])
ink_and_comp()
render(N)
