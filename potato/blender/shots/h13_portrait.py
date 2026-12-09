# 39.20-42.70 s: "Понимаешь, он мог переболеть холерой почти сорок лет назад, и тело помнило врага."
# v6: Munich 1854 (own place, sepia): a street in the 1854 epidemic, the young Pettenkofer lies sick on the cobbles among
# others, gets up, and the 1854 medal appears on his chest; push in on the medal.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
CITY_MODE = "street"
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_city.py"), encoding="utf-8").read())
CARD_TINT = (1.06, 0.95, 0.82)
N = 105
row(-15, -13.6, 1, 0, 6, 0.0); row(-15, 13.6, 1, 0, 6, math.pi)
sidewalk_rect(-20, 20, -9.2, -7.0); sidewalk_rect(-20, 20, 7.0, 9.2)
for x in (-6, 6): lamp(x, -7.6)
SBB = boxo((3.6, 0.12, 1.0), (0.6, -8.92, 4.6), flat("#3a2a1c", 0.7), bevel=0.02)
SB = text3d("МЮНХЕН · 1854", (0.6, -8.84, 4.6), 0.42, "#f2e2b8", depth=0.02, name="sign1854")
for o_ in (SB, SBB): keyed(o_, "scale", [(1, (1, 1, 1)), (12, (1, 1, 1)), (20, (0, 0, 0)), (105, (0, 0, 0))])   # v6b: it was cut by the frame edge as the camera dropped
cart(-4.5, -6.2, 0.15); barrel(3.4, -7.4); barrel(3.9, -7.1)
seqcard("h13y_pett", (0.1, -4.6, 0.14), 1.85, N)
for tr, x, y in [("h17_p0", -2.6, -5.6), ("h17_p3", 2.6, -5.9), ("h17_p2", -3.6, -6.4), ("h17_p4", 4.4, -5.2)]:
    seqcard(tr, (x, y, 0.14), 1.74, N)
SUN.data.energy = 2.8
camera([
    (1, (1.6, 2.2, 2.6), (0.4, -6.5, 2.3), 24),
    (40, (0.9, -1.2, 1.05), (0.2, -4.6, 0.65), 27),
    (60, (0.6, -1.5, 1.4), (0.15, -4.6, 1.3), 28),
    (105, (0.35, -2.75, 1.45), (0.15, -4.6, 1.35), 33),
], fstop=8.0)
ink_and_comp(fade=(6, 60, 0.6), saturation=0.62)
render(N)
