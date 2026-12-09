# 25.20-29.70 s: "Ему семьдесят три, студенты вызвались выпить вместо него. Он отказался: если я ошибаюсь, умру..."
# v6: the lecture hall (own place): close on the cake 73 on the lectern -> crane up revealing the tiers of eager students
# with hands up -> push in on the refusal.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
PAL_OVERRIDE = dict(wall_a="#8a5a32", wall_b="#ead3a0", rug_a="#7a2f3a", rug_b="#e8b84a", wain="#4a2c1c", curtain="#2f5a7a"); LAB_PROPS = False
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_extra.py"), encoding="utf-8").read())
N = 135
ROWS = [(-1.3, 0.0), (-2.3, 0.42), (-3.3, 0.84)]
tiers(ROWS)
blackboard(0.0, 3.35, "ХОЛЕРА · 1892")
zt = lectern(0.15, 0.2)
cake73((0.15, 0.2, zt))
seqcard("h09_pett", (0.75, 0.95, 0.012), 1.85, N)
seqcard("h09_studA", (-0.9, -1.3, 0.0), 1.78, N)
seqcard("h09_studB", (1.3, -1.3, 0.0), 1.75, N)
for i, (tr, x, r) in enumerate([("h17_p9", -2.4, 1), ("h17_p11", 0.2, 1), ("h17_p13", 2.6, 1), ("h17_p15", -1.2, 2), ("h17_p8", 1.4, 2), ("h17_p10", -3.0, 2), ("h17_p12", 3.0, 1)]):
    y, z = ROWS[r]; seqcard(tr, (x, y, z), 1.74 + 0.04 * (i % 3), N)
camera([
    (1, (-0.35, 0.77, 1.4), (0.15, 0.2, 1.3), 30),
    (10, (-0.3, 0.82, 1.45), (0.15, 0.2, 1.32), 30),
    (19, (-0.6, 1.9, 2.5), (0.15, 0.1, 1.3), 28),
    (30, (0.6, 4.4, 2.45), (0.2, -1.6, 1.4), 22),
    (66, (0.5, 4.1, 2.2), (0.25, -1.4, 1.4), 22),
    (84, (0.85, 3.0, 1.6), (0.75, 0.95, 1.5), 28),
    (135, (0.8, 2.45, 1.5), (0.75, 0.95, 1.55), 32),
])
ink_and_comp()
render(N)
