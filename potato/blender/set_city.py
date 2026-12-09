# Hamburg 1892 city set. Exec'd after core.py. CITY_MODE: "square" (board in a square, crowd), "grid" (aerial blocks,
# Hamburg/Altona border, Altona sand-filter waterworks, pipe), "street" (one street crossing the border of the quarter).
import random
CARD_TINT = (1.0, 0.98, 0.97)
sc.eevee.use_raytracing = False   # v6: raytraced GI picked up the emissive cards and painted every cobble a different pastel hue
CITY_MODE = globals().get("CITY_MODE", "square")
rng = random.Random(7)

def cobble(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); vr = nt.nodes.new("ShaderNodeTexVoronoi"); vr.feature = "DISTANCE_TO_EDGE"; vr.inputs["Scale"].default_value = 3.2
    nt.links.new(tc.outputs["Object"], vr.inputs[0])
    vc = nt.nodes.new("ShaderNodeTexVoronoi"); vc.inputs["Scale"].default_value = 3.2; nt.links.new(tc.outputs["Object"], vc.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.03; rp.color_ramp.elements[0].color = hexc("#3e352f"); rp.color_ramp.elements[1].position = 0.08; rp.color_ramp.elements[1].color = hexc("#8f8172")
    nt.links.new(vr.outputs["Distance"], rp.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(vc.outputs["Color"], bw.inputs[0])          # per-stone brightness, no hue
    mp = nt.nodes.new("ShaderNodeMapRange"); mp.inputs[3].default_value = 0.78; mp.inputs[4].default_value = 1.08; nt.links.new(bw.outputs[0], mp.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    nt.links.new(rp.outputs[0], mx.inputs[6]); nt.links.new(mp.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9

GROUND = tex_mat("cobble", cobble)
SIDEWALK = flat("#c9bba6", 0.85); CURB = flat("#8d8378", 0.8)
IRON = flat("#2b2a33", 0.4); WOOD = flat("#7a4a2a", 0.7); LEAF = flat("#4f9a3c", 0.7); LEAF2 = flat("#6cb84a", 0.7)

bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); g0 = bpy.context.object; g0.data.materials.append(GROUND)

def house(x, y, rotz, v=None):
    v = rng.randrange(4) if v is None else v
    o = imp("house%d" % v, (x, y, 0), rotz, 1.0)
    if globals().get("HOUSE_VAR"):   # v6 aerial: no clones - every house its own height, width and a slight turn
        o.scale = (rng.uniform(0.9, 1.08), rng.uniform(0.75, 1.3), rng.uniform(0.92, 1.06)); o.rotation_euler[2] += rng.uniform(-0.04, 0.04)
    return o

def row(x0, y0, dx, dy, n, rotz, gap=6.0):
    """n houses in a line starting at (x0, y0), direction (dx, dy), facades facing rotz (0 = +Y)."""
    for i in range(n): house(x0 + dx * gap * i, y0 + dy * gap * i, rotz)

def lamp(x, y):
    cylo(0.07, 3.6, (x, y, 1.8), IRON, verts=12); cylo(0.14, 0.2, (x, y, 0.1), IRON, verts=12)
    boxo((0.32, 0.32, 0.42), (x, y, 3.8), flat("#ffe2a0", 0.3, emit=3.0 if globals().get("LAMPS_ON") else 0.0), bevel=0.02)   # v6: daytime lamps are off
    bpy.ops.mesh.primitive_cone_add(radius1=0.3, radius2=0.02, depth=0.25, location=(x, y, 4.12)); bpy.context.object.data.materials.append(IRON)

def barrel(x, y):
    o = cylo(0.32, 0.8, (x, y, 0.4), WOOD, verts=20)
    for z in (0.12, 0.68): cylo(0.335, 0.05, (x, y, z), IRON, verts=20)

def crate(x, y, s=0.6, r=0.0):
    boxo((s, s, s), (x, y, s / 2), flat("#a8743f", 0.8), rot=(0, 0, r), bevel=0.02)

def tree(x, y, s=1.0):
    cylo(0.16 * s, 2.4 * s, (x, y, 1.2 * s), flat("#6a4224", 0.8), verts=10)
    for i, (dx, dy, dz, r) in enumerate([(0, 0, 3.2, 1.3), (0.6, 0.3, 2.7, 0.9), (-0.6, -0.2, 2.8, 0.95), (0.1, -0.5, 3.6, 0.8)]):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r * s, subdivisions=2, location=(x + dx * s, y + dy * s, dz * s))
        o = bpy.context.object; o.data.materials.append(LEAF if i % 2 else LEAF2); bpy.ops.object.shade_smooth()

def cart(x, y, r=0.0):
    par = bpy.data.objects.new("cart", None); sc.collection.objects.link(par)
    parts = [boxo((2.0, 1.1, 0.12), (0, 0, 0.75), WOOD, bevel=0.02), boxo((2.0, 0.06, 0.4), (0, 0.55, 0.95), WOOD), boxo((2.0, 0.06, 0.4), (0, -0.55, 0.95), WOOD),
             boxo((1.6, 0.05, 0.05), (1.75, 0.3, 0.6), WOOD, rot=(0, -0.25, 0)), boxo((1.6, 0.05, 0.05), (1.75, -0.3, 0.6), WOOD, rot=(0, -0.25, 0))]
    for sy in (-0.62, 0.62):
        w = cylo(0.45, 0.08, (-0.2, sy, 0.45), WOOD, rot=(math.radians(90), 0, 0), verts=18); parts.append(w)
        parts.append(cylo(0.08, 0.1, (-0.2, sy, 0.45), IRON, rot=(math.radians(90), 0, 0), verts=10))
    for p in parts: p.parent = par
    par.location = (x, y, 0); par.rotation_euler = (0, 0, r); return par

def sidewalk_rect(x0, x1, y0, y1):
    boxo((x1 - x0, y1 - y0, 0.14), ((x0 + x1) / 2, (y0 + y1) / 2, 0.07), SIDEWALK)

# ---------- layouts ----------
if CITY_MODE == "square":
    # 30x30 m square, houses on all four sides facing the centre, notice board in the middle
    S = 15.0
    row(-12, -S - 4.6, 1, 0, 5, 0.0)                 # north side, facades +Y (towards the square)
    row(-12, S + 4.6, 1, 0, 5, math.pi)              # south side, facades -Y
    row(-S - 4.6, -9, 0, 1, 4, -math.pi / 2)         # west side, facades +X
    row(S + 4.6, -9, 0, 1, 4, math.pi / 2)           # east side, facades -X
    for (a, b, c, d) in [(-15, 15, -15.9, -15), (-15, 15, 15, 15.9), (-15.9, -15, -15, 15), (15, 15.9, -15, 15)]: sidewalk_rect(a, b, c, d)
    for x, y in [(-8, -13.5), (8, -13.5), (-13.5, 6), (13.5, 6), (6, 13.5), (-6, 13.5)]: lamp(x, y)
    for x, y in [(-11, -12.6), (-10.2, -12.9), (12.2, 10.5)]: barrel(x, y)
    for x, y, r in [(-12.5, 12.0, 0.3), (-11.8, 12.4, 0.1), (11.0, -12.4, 0.5)]: crate(x, y, 0.6, r)
    cart(9.5, 9.0, 0.6)
    tree(-11, 9, 1.1); tree(11, -9, 1.0)
    imp("street_pump", (-6.0, 7.5, 0), 0.4, 1.0)
    # notice board on two posts
    for dx in (-1.25, 1.25): cylo(0.08, 3.3, (dx, 0, 1.65), WOOD, verts=10)
    boxo((2.7, 0.12, 1.95), (0, -0.02, 2.25), flat("#3a2a1c", 0.7), bevel=0.02)
    BOARD = picture(os.path.join(TEX, "board"), (0, 0.05, 2.25), (2.55, 1.79), frames=globals().get("BOARD_FRAMES", 105), name="board", emit=0.2)
    for sx_ in (-1, 1):   # v6: a gable roof of two planks (the squashed 4-sided cone poked through the board as a pink triangle)
        boxo((1.62, 0.36, 0.06), (sx_ * 0.73, -0.02, 3.62), flat("#7a2b32", 0.6), rot=(0, sx_ * 0.42, 0), bevel=0.01)

elif CITY_MODE in ("grid", "street"):
    pass  # built by the shot (see h15_border.py / h17_street.py), using row/lamp/barrel/... helpers above

# ---------- outdoor light: warm low sun, sky ----------
W_ = set_world("#a9d6ff", 0.42); sky_gradient(W_, [(0.0, "#eef0f6"), (0.12, "#b9d8f6"), (0.45, "#6aa6e6")], 0.55)   # v6: a real sky; stronger blue ambient tints the shadows
HAZE = globals().get("HAZE", 0.0)   # world volume blacks out the sky light in EEVEE (h13/h15 went black): local shaft volumes only
if HAZE:
    vs_ = W_.node_tree.nodes.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = HAZE; vs_.inputs["Color"].default_value = hexc("#cfdcf2")
    W_.node_tree.links.new(vs_.outputs[0], W_.node_tree.nodes["World Output"].inputs["Volume"])   # distance haze (layers of depth)
SUN = light("SUN", (0, 0, 30), 3.6, (1.0, 0.88, 0.7), rot=(math.radians(58), 0, math.radians(35)))
SUN.data.angle = math.radians(2.0)

