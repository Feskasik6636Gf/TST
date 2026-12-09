# 12.20-16.90 s Munich: "Но наш профессор, Петтенкофер, восемь лет отмахивался от Коха: микроб — полдела, нужна ещё грязная земля."
# Hero turn, calendar flips 1884->1892 while he waves Koch off, finger "half", then points hard at the soil jar
# (the jar stands on the table from the first frame, in the foreground).
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
N = 141
picture(os.path.join(TEX, "year"), (-0.4, -3.9, 2.1), (0.62, 0.5), frames=N, name="calendar")
soil_jar((-0.35, -0.25, 0.86), 1.3)
seqcard("h05_pett", (0.35, 1.05, 0.012), 1.85, N)
seqcard("h05_studA", (1.35, 0.4, 0.012), 1.78, N)
seqcard("h05_studB", (0.85, 0.3, 0.012), 1.75, N)
camera([
    (1, (-0.3, 3.9, 0.85), (0.45, 0.3, 1.4), 26),     # low hero wide: him centre, students behind left, jar right
    (40, (0.3, 3.6, 1.5), (0.2, -0.6, 1.6), 28),      # rises: calendar flipping over his shoulder
    (80, (0.55, 3.0, 1.35), (0.3, 1.05, 1.35), 32),   # medium for the finger
    (141, (0.3, 2.6, 1.2), (-0.02, 0.35, 1.2), 26),   # slides right and down: him pointing, jar big on the right
])
ink_and_comp()
render(N)
