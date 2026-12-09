# 0.0-4.4 s HOOK: the professor drinks the cloudy glass in three gulps, slams it, smug look; students shocked.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
N = 132
seqcard("hook_pett", (0.3, 0.8, 0.012), 1.85, N)
seqcard("hook_studA", (-0.8, 0.35, 0.012), 1.78, N)
seqcard("hook_studB", (1.4, 0.3, 0.012), 1.75, N)
camera([
    (1, (0.75, 2.5, 1.42), (0.17, 0.8, 1.33), 32),
    (28, (0.45, 2.25, 1.2), (0.3, 0.8, 1.36), 32),
    (46, (0.3, 2.55, 0.85), (0.3, 0.8, 1.22), 30),
    (58, (2.0, 4.6, 2.1), (0.25, 0.1, 1.05), 24),
    (95, (0.5, 5.0, 1.65), (0.3, 0.35, 1.2), 23),
    (132, (-1.0, 4.9, 1.5), (0.3, 0.35, 1.2), 22),
])
ink_and_comp()
render(N)
