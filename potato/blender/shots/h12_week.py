# 33.90-39.20 s: "Неделю его крутило, анализы кишели теми самыми запятыми. Но он выжил. Как это возможно?"
# v6: his bedroom (own place, not the lab). A sick week in bed: four slow nights (window, candle), macro on the petri dish
# on the nightstand; at dawn he throws the quilt off and springs up on the mattress.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
PAL_OVERRIDE = dict(wall_a="#3f7f6a", wall_b="#efe2bf", rug_a="#2f4a7a", rug_b="#e8b84a", wain="#5a3420", curtain="#c94a4a"); LAB_PROPS = False
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_extra.py"), encoding="utf-8").read())
N = 159
quilt = bed(0.3, -2.85, 0.0)
zt = nightstand(-1.25, -3.3)
dish = petri((-1.2, -3.32, zt)); keyed(dish, "rotation_euler", [(1, (0, 0, 0)), (159, (0, 0, 2.4))])
wardrobe(3.3, -3.55)
picture(os.path.join(TEX, "days"), (-1.2, -3.9, 2.0), (0.62, 0.5), frames=N, name="calendar")
seqcard("h12_pett", (1.02, -2.85, 0.66), 1.85, N)   # feet at the foot end, head lands on the pillow
nights = [(1, 0)]
for i in range(4):   # four slow nights during the sick week (each dusk 6 frames, night 6, dawn 6)
    a = 4 + i * 21; nights += [(a, 0), (a + 6, 1), (a + 12, 1), (a + 18, 0)]
nights += [(88, 0.5), (100, 0)]
daynight(nights)
candle(-1.38, -3.2, zt, nights)
# the quilt flies off when he springs up (f98-110)
keyed(quilt, "location", [(1, quilt.location[:]), (97, quilt.location[:]), (108, (2.3, -1.6, 0.25))])
keyed(quilt, "rotation_euler", [(1, (0, 0, 0)), (97, (0, 0, 0)), (108, (0.9, 0.2, 0.5))])
camera([
    (1, (0.2, 0.9, 1.7), (0.1, -2.85, 0.95), 28),
    (24, (0.05, 0.6, 1.55), (0.0, -2.85, 0.95), 30),
    (38, (-1.55, -2.3, 1.2), (-1.2, -3.32, 0.58), 32),   # v6b: beside the nightstand, clear of the headboard post (it filled the frame)
    (66, (-1.7, -2.45, 1.1), (-1.2, -3.32, 0.58), 34),
    (82, (0.7, 0.9, 1.5), (0.5, -2.85, 1.05), 26),
    (115, (1.0, 0.2, 1.3), (1.0, -2.85, 1.7), 28),
    (159, (1.0, -0.6, 1.75), (1.0, -2.85, 2.0), 34),
])
ink_and_comp()
render(N)
