# 7.80-9.90 s Berlin: "Роберт Кох уже знал виновника: микроба-запятую." Koch bent over the microscope looks up
# knowingly, dives back in; the camera flies over his shoulder INTO the eyepiece (cut to the micro world).
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
PAL_OVERRIDE = dict(wall_a="#3a6f8a", wall_b="#d6e6e4", rug_a="#2f5a7a", rug_b="#d9c98a", wain="#6a3a2a", curtain="#9a2f34")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
boxo((3.3, 0.05, 0.46), (0.3, -3.94, 3.82), flat("#1f2a33", 0.6), bevel=0.01)   # v6: Berlin, not Munich: the institute's sign
text3d("ИНСТИТУТ КОХА · БЕРЛИН", (0.3, -3.905, 3.82), 0.2, "#f2e6c8", depth=0.01, name="kochsign")
for x_ in (-3.2, 3.4):   # microbe posters instead of the Munich pictures
    boxo((0.62, 0.03, 0.8), (x_, -3.91, 2.95), flat("#efe6cf", 0.7)); comma((x_, -3.88, 3.0), 0.12, 0.4, color="#2f9ca2", emit=0.3, tilt=1.57)
N = 63
move_root("microscope", (-0.8, -0.3, 0.86), 0.5)
seqcard("h03_koch", (-0.25, 0.42, 0.012), 1.85, N)
bpy.context.view_layer.update(); e = top_point("microscope")
camera([
    (1, (0.45, 2.5, 1.35), (-0.45, 0.0, 1.2), 30),
    (28, (0.15, 1.8, 1.5), (-0.6, -0.15, 1.3), 32),
    (48, (e.x + 0.25, e.y + 0.55, e.z + 0.35), (e.x, e.y, e.z), 30),
    (63, (e.x, e.y + 0.02, e.z + 0.06), (e.x, e.y - 0.01, e.z - 0.2), 30),
], fstop=4.0)
ink_and_comp()
render(N)
