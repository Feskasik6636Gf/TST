# 29.70-31.15 s: "...как солдат на поле боя." v6: a real battlefield at dusk (not the lab): sandbags, cannon, wire, smoke,
# two shell bursts behind him; spiked helmet, salute with the glass, flag; low hero angle.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
CARD_TINT = (1.08, 0.9, 0.78)
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
CARD_TINT = (1.08, 0.9, 0.78)
exec(open(os.path.join(B, "set_extra.py"), encoding="utf-8").read())
N = 44
CLIP = (0.1, 400.0)
build_field(N)
flag_tricolor((0.75, -0.5))
seqcard("h10_pett", (0.0, 0.0, 0.0), 1.85, N)
camera([
    (1, (0.25, 2.6, 0.95), (0.0, -2.0, 1.25), 22),   # sees the ground, sandbags, cannon and the bursts behind him
    (44, (0.45, 2.25, 0.9), (0.0, -2.0, 1.3), 22),
], fstop=4.0)
ink_and_comp(bloom_strength=0.6)
render(N)
