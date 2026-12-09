# 49.60-50.90 s: "...как кофе через фильтр." Porcelain filter on a pot: brown water in, clear drops out.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_lab.py"), encoding="utf-8").read())
N = 39
imp("coffee_filter", (0.35, -0.3, 1.1), 0.0, 1.9)
cylo(0.1, 0.05, (0.35, -0.3, 0.895), liquid("#8fd0ff", clear=True))  # filtered water in the pot
for i in range(5):
    d = bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(0.35, -0.3, 1.1)); d = bpy.context.object; d.scale = (1, 1, 1.4)
    d.data.materials.append(flat("#d8f0ff", 0.1, 0.6)); bpy.ops.object.shade_smooth()
    t0 = i * 8
    keyed(d, "location", [(1 + t0, (0.35, -0.3, 1.12)), (9 + t0, (0.35, -0.3, 0.97)), (10 + t0, (0.35, -0.3, 1.12)), (18 + t0, (0.35, -0.3, 0.97)), (19 + t0, (0.35, -0.3, 1.12)), (27 + t0, (0.35, -0.3, 0.97)), (28 + t0, (0.35, -0.3, 1.12)), (36 + t0, (0.35, -0.3, 0.97))], interp="LINEAR")
camera([
    (1, (0.75, 1.0, 1.85), (0.35, -0.3, 1.05), 28),
    (39, (0.55, 0.45, 1.25), (0.35, -0.3, 1.12), 30),
], fstop=2.8)
ink_and_comp()
render(N)
