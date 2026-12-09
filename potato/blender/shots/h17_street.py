# 50.90-54.20 s: "На соседних улицах холера. В квартале ни одного больного."
# One street, trucking left to right: the neighbouring street (black mourning flags, the sick lying on the cobbles, grey
# light) gives way at the quarter's edge to sun, flowers and cheerful townsfolk around the clean-water pump.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
CITY_MODE = "street"
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_city.py"), encoding="utf-8").read())
N = 99
row(-27, -13.6, 1, 0, 10, 0.0)         # south houses, facades +Y (towards the street and camera)
row(-27, 13.6, 1, 0, 10, math.pi)      # north houses behind the camera
sidewalk_rect(-32, 32, -9.2, -7.0); sidewalk_rect(-32, 32, 7.0, 9.2)
for x in (-20, -8, 4, 16): lamp(x, -7.6)
# neighbouring street (x < 0): black mourning flags hanging from windows, a closed cart, grey cool light
# v6b: no flags (the poles and planes read as dark boxes between the houses)
cart(-10.5, -6.0, 0.1)
for x, y in [(-10.5, -5.8)]: boxo((1.8, 0.7, 0.45), (x, y, 1.15), flat("#2b2a33", 0.8), bevel=0.02)
gloom = light("AREA", (-6, 2, 9), 1200, (0.55, 0.62, 0.8), 18, rot=(math.radians(20), 0, 0))
DEFER.append(lambda: shaft_volume((-10, -3, 4), (20, 14, 8), 0.02, (0.72, 0.74, 0.86)))   # grey miasma over the sick street
# the quarter (x > 0): sunlit, flower boxes, the clean-water pump with a blue water stream
imp("street_pump", (4.6, -6.0, 0.12), 0.2, 1.1)
for x in (1.8, 5.4, 9.0):
    for z in (3.4, 6.9):
        boxo((1.4, 0.35, 0.3), (x, -8.7, z), flat("#8a5a32", 0.7))
        for k in range(5):
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.18, subdivisions=1, location=(x - 0.55 + k * 0.27, -8.6, z + 0.25))
            bpy.context.object.data.materials.append(flat(["#e84a5f", "#ffd84a", "#f28ab2", "#ffffff"][k % 4], 0.6))
sunq = light("SPOT", (12, 6, 14), 25000, (1.0, 0.85, 0.6), 0.5, target=(5, -6, 0)); sunq.data.spot_size = math.radians(55); sunq.data.spot_blend = 0.4
boxo((0.5, 14, 0.08), (0, 0, 0.06), flat("#f2b51c", 0.6, emit=0.5))   # the quarter's edge line across the street
SUN.data.energy = 2.2
# people
SICK = [(-9.2, -4.9), (-8.1, -3.5), (-6.9, -5.3), (-5.6, -3.7), (-4.4, -5.1), (-3.2, -3.5), (-2.1, -5.2), (-1.0, -3.9)]   # dense: the camera is close (people ~1/3 of the frame)
WELL = [(1.3, -4.2), (2.5, -5.4), (3.6, -3.6), (5.9, -4.4), (6.9, -5.6), (7.9, -3.7), (9.0, -4.8), (10.1, -3.9)]
for i, (x, y) in enumerate(SICK + WELL):
    seqcard("h17_p%d" % i, (x, y, 0.14), 1.72 + 0.05 * (i % 3), N)
camera([
    (1, (-8.0, 1.2, 1.6), (-8.0, -5, 1.15), 22),
    (42, (-2.6, 1.2, 1.65), (-2.6, -5, 1.15), 22),
    (62, (1.2, 1.1, 1.7), (1.4, -5, 1.2), 22),
    (99, (7.6, 1.0, 1.6), (7.8, -5, 1.15), 23),
], fstop=8.0)
ink_and_comp(fade=(6, 60, 0.6))
render(N)
