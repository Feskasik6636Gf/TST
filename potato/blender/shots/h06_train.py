# 16.90-20.50 s: "И холеру ему прислали люди самого Коха. Прямо из Гамбурга."
# Low by the track: the locomotive rushes at us and past (rods pumping, smoke), the camera swings to pick up the post wagon
# and tracks it so the sign "ПОЧТА ГАМБУРГ → МЮНХЕН" sits centre frame on "прямо из Гамбурга".
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
N_FR = 108; X0 = -20.0; SPEED = 9.0
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_rail.py"), encoding="utf-8").read())
N = N_FR
camera([
    (1, (-6.0, -2.8, 0.7), (-16.0, 0, 1.8), 24),     # low by the rails, the loco charges at us
    (26, (-6.0, -2.9, 0.75), (-9.0, 0, 1.7), 21),
    (44, (-6.3, -3.4, 0.95), (-6.6, 0, 1.8), 20),     # drivers and rods thunder past
    (64, (-12.5, -5.0, 1.4), (-17.0, 0, 1.9), 26),    # swing back: the post wagon comes
    (84, (-10.3, -5.6, 1.7), (-10.3, 0, 2.5), 26),    # sign centre frame, then track with it (monotonic x: no ease stall)
    (96, (-6.7, -5.7, 1.8), (-6.7, 0, 2.52), 26),     # keys spaced at the train's speed: the sign stays centred
    (108, (-3.1, -5.8, 1.9), (-3.1, 0, 2.55), 26),
], fstop=5.6)
ink_and_comp(fade=(6, 60, 0.6), saturation=1.3)
render(N)
