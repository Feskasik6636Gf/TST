# 31.15-33.90 s: "И выпил. На вкус как чистейшая вода." Quick drink, lip smack, delight, chef's kiss; pull back to the stunned students.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
N = 82
seqcard("h11_pett", (0.3, 0.8, 0.012), 1.85, N)
seqcard("h11_studA", (-0.8, 0.4, 0.012), 1.78, N)
seqcard("h11_studB", (1.4, 0.35, 0.012), 1.75, N)
camera([
    (1, (0.62, 2.2, 1.45), (0.22, 0.8, 1.42), 34),
    (40, (0.6, 2.3, 1.42), (0.25, 0.8, 1.42), 33),
    (82, (0.8, 4.2, 1.55), (0.3, 0.45, 1.25), 25),
])
ink_and_comp()
render(N)
