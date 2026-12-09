# 20.50-22.80 s: "Сначала он выпил соды, чтобы погасить кислоту в желудке." Fizzing glass, gulp, hiccup, belly pat.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
N = 69
seqcard("h07_pett", (0.3, 0.8, 0.012), 1.85, N)
glass_cyl(0.05, 0.28, (-0.2, -0.3, 0.86), "#dff2ff", 0.85)  # soda siphon bottle stand-in
camera([
    (1, (0.75, 2.5, 1.42), (0.17, 0.8, 1.33), 32),
    (40, (0.6, 2.35, 1.3), (0.22, 0.8, 1.36), 33),
    (69, (0.95, 2.45, 1.25), (0.3, 0.8, 1.3), 31),
])
ink_and_comp()
render(N)
