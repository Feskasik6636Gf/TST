# 56.40-59.00 s: "Всё решало то, что в стакане." He raises the clear glass to the camera, smug.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
N = 78
seqcard("h19_pett", (0.3, 0.8, 0.012), 1.85, N)
camera([
    (1, (0.8, 3.3, 1.45), (0.3, 0.8, 1.35), 28),
    (54, (0.5, 2.8, 1.5), (0.3, 0.8, 1.5), 32),   # v6b: the glass (screen-right of his face) stays in frame   # v6: the edit ends at f50 (tail trimmed to 0.2 s after the last word)
])
ink_and_comp()
render(N)
