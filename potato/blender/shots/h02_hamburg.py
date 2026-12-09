# 4.30-7.80 s: "В Гамбурге в тот год заболели семнадцать тысяч. Умер каждый второй."
# Crane from above the roofs down to the notice board counting the sick; pull back as every second townsperson keels over.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
CITY_MODE = "square"; BOARD_FRAMES = 105
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_city.py"), encoding="utf-8").read())
N = 105
CROWD = [(-3.6, 4.0), (-2.4, 5.6), (-1.2, 3.6), (-0.2, 6.4), (1.0, 4.0), (2.1, 5.8), (3.3, 4.4), (3.9, 7.0), (-3.9, 7.4), (-1.8, 8.0), (0.6, 8.6), (2.6, 8.4), (-0.8, 10.2), (1.7, 10.6)]
for i, (x, y) in enumerate(CROWD):
    seqcard("h02_p%d" % i, (x * 0.75, y * 0.85, 0.15), 1.72 + 0.06 * ((i * 7) % 3), N)
camera([
    (1, (10, 13, 30), (0, 2, 1), 26),        # high above the square (inside it: no house walls on the way down)
    (40, (2, 13, 5.2), (0, 0, 2.3), 28),      # down over the crowd's heads to the board: the count runs
    (58, (0.3, 7.0, 4.8), (0, 0, 2.3), 30),   # closer: 17 000
    (76, (0, 13.8, 11.5), (0, 4.4, 0.3), 21),  # pull back and up (stays inside the square): every second one falls
    (105, (0, 14.5, 13), (0, 4.5, 0.0), 22),
], fstop=8.0)
ink_and_comp(fade=(8, 60, 0.6))
render(N)
