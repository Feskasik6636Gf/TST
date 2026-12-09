# 45.10-49.60 s: "Но спор решил один квартал. Земля под ним гамбургская, а вода из Альтоны, процеженная через песок..."
# Aerial over the blocks: Hamburg (south) | red border | Altona (north). One Hamburg quarter by the border lights up;
# the camera rises to the Altona sand-filter waterworks; a blue pipe grows from the filters into the glowing quarter.
import os; B = os.environ.get("RC_BLENDER") or os.path.join(os.getcwd(), "blender")
CITY_MODE = "grid"; HOUSE_VAR = True   # aerial: 150 m of air; varied houses
exec(open(os.path.join(B, "core.py"), encoding="utf-8").read())
exec(open(os.path.join(B, "set_city.py"), encoding="utf-8").read())
CLIP = (0.5, 1500.0)   # aerial: the default 100 m far clip cut the distant houses into floating roofs
N = 135
def block(cx, cy, skip=False):
    if skip: return
    for i in range(3):
        house(cx - 6 + i * 6, cy - 10.0, math.pi)      # south side, facades -Y
        house(cx - 6 + i * 6, cy + 10.0, 0.0)          # north side, facades +Y
    house(cx - 10.0, cy, -math.pi / 2); house(cx + 10.0, cy, math.pi / 2)
    sidewalk_rect(cx - 12, cx + 12, cy - 12, cy + 12)
    for dx_, dy_ in ((-3.5, -2.5), (3.0, 2.0), (0.5, -4.0)): tree(cx + dx_, cy + dy_, 1.5)   # courtyard trees
QUARTER = (0, -17)
for bx_ in (-26, 0, 26):
    for by in (-45, -17, 17, 45):
        block(bx_, by, skip=(by == 45 and bx_ >= 0))
# the Elbe along the south edge of Hamburg, with a quay
boxo((240, 16, 0.1), (0, -68, 0.05), flat("#3f7fc4", 0.15, emit=0.15)); boxo((240, 1.2, 0.6), (0, -59.6, 0.3), flat("#9a8f80", 0.8))
text3d("ЭЛЬБА", (-18, -68, 0.3), 4.0, "#d6ecff", rot=(0, 0, 0), depth=0.2, emit=0.4)
# border: red dashes across the street at y = 0, labels on the cobbles
for x in range(-40, 41, 3): boxo((1.8, 0.35, 0.06), (x, 0, 0.05), flat("#c0392b", 0.6, emit=0.6))
LH = text3d("ГАМБУРГ", (0, -9, 24), 8.0, "#e53935", rot=(0, 0, 0), depth=0.6, emit=0.5)
keyed(LH, "scale", [(1, (1, 1, 1)), (14, (1, 1, 1)), (22, (0, 0, 0)), (108, (0, 0, 0)), (118, (1, 1, 1))])   # the descent passes right through it   # map labels hover over the roofs (long lens = map look)
LA = text3d("АЛЬТОНА", (-2, 17, 24), 6.0, "#1e88e5", rot=(0, 0, 0), depth=0.6, emit=0.5)
keyed(LA, "scale", [(1, (1, 1, 1)), (13, (1, 1, 1)), (19, (0, 0, 0)), (96, (0, 0, 0)), (106, (1, 1, 1))])   # tucked away while the camera flies over it (it was cut in half)
# the quarter's glow: warm ring + light from above, fading in on "один квартал"
ring = flat("#ffd27a", 0.4, emit=0.0); qx, qy = QUARTER
for (sx, sy, x, y) in [(25, 0.6, qx, qy - 12.5), (25, 0.6, qx, qy + 12.5), (0.6, 25, qx - 12.5, qy), (0.6, 25, qx + 12.5, qy)]:
    boxo((sx, sy, 0.3), (x, y, 0.2), ring)
bsdf = ring.node_tree.nodes["Principled BSDF"]
keyed(bsdf.inputs["Emission Strength"], "default_value", [(1, 0.0), (12, 0.0), (26, 3.0), (135, 3.0)])
glow = light("AREA", (qx, qy, 30), 0, (1.0, 0.82, 0.5), 26)
keyed(glow, "data.energy", [(1, 0), (12, 0), (26, 9000), (135, 9000)])   # 60 kW blew the quarter out to white
# Altona waterworks: six sand-filter basins with water, a pump house with a chimney
SAND = flat("#e3c98a", 0.9); CONC = flat("#b9b2a6", 0.8); WATER = mat("glasswater", lambda nt, b: (b.inputs["Base Color"].__setattr__("default_value", hexc("#5fb0e8")), b.inputs["Alpha"].__setattr__("default_value", 0.55), b.inputs["Roughness"].__setattr__("default_value", 0.05)))
for i in range(6):
    x = -2 + (i % 3) * 13; y = 38 + (i // 3) * 13
    boxo((11, 11, 0.5), (x, y, 0.25), CONC); boxo((10, 10, 0.1), (x, y, 0.45), SAND)
    boxo((10, 10, 0.06), (x, y, 0.6), WATER)
    for k in range(4): boxo((10, 0.12, 0.08), (x, y - 4 + k * 2.6, 0.52), flat("#c9ad6e", 0.9))   # sand ripples
house(36, 46, 0.0, 2)
cylo(0.9, 16, (40, 49, 8), flat("#9a4a3a", 0.8), verts=20)
LF = text3d("ФИЛЬТРЫ", (11, 37, 24), 3.6, "#1e88e5", rot=(0, 0, 0), depth=0.4, emit=0.5)
keyed(LF, "scale", [(1, (1, 1, 1)), (10, (1, 1, 1)), (16, (0, 0, 0)), (96, (0, 0, 0)), (106, (1, 1, 1))])   # v6b: cut by the right edge while the camera was over the filters   # v6: hovering like the town labels (at z 4 the houses hid it)
# the pipe: grows from the filters, across the border, into the quarter (bevel_factor_end animated)
cu = bpy.data.curves.new("pipe", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = 4; cu.use_fill_caps = True
sp = cu.splines.new("POLY"); P_ = [(11, 34, 1.1), (11, 31, 23), (11, 12, 23), (6, -2, 23), (1, -11, 21), (0, -17, 1.5)]   # an aqueduct over the roofs (at 1 m it ran inside the houses)
sp.points.add(len(P_) - 1)
for i, p in enumerate(P_): sp.points[i].co = (p[0], p[1], p[2], 1)
pipe = bpy.data.objects.new("pipe", cu); sc.collection.objects.link(pipe); pipe.data.materials.append(flat("#2f8cff", 0.3, emit=2.2))
keyed(pipe, "data.bevel_factor_end", [(1, 0.0), (64, 0.0), (118, 1.0), (135, 1.0)])
camera([
    (1, (0, -120, 150), (0, -5, 0), 45),      # both towns, the border between them (long lens: reads as a map)
    (34, (0, -62, 80), (0, -17, 0), 40),      # down to the quarter as it lights up
    (70, (4, -20, 110), (6, 30, 0), 42),      # up the map to the Altona filters
    (135, (2, -95, 140), (2, 8, 0), 42),      # pull back: the blue pipe joins filters and quarter
], fstop=0)
ink_and_comp(fade=(40, 220, 0.6), thickness=2.6, saturation=1.3)
render(N)
