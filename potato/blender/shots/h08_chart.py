# 22.80-25.20 s: "Ту самую, что убивает микробов." v6: we fly inside the stomach: a pink folded cave over a glowing acid lake;
# soda bubbles rise, the commas tumble in and burn up in orange flares.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_extra.py"), encoding="utf-8").read())
N = 72
build_stomach(N)
camera([
    (1, (0.0, 6.5, 1.8), (0.0, -2.0, 0.0), 24),
    (72, (0.4, 3.2, 0.9), (0.0, -2.0, -0.6), 27),
], fstop=0)
ink_and_comp(thickness=2.6, fade=None, bloom_threshold=1.0, bloom_strength=0.7, saturation=1.2)
render(N)
