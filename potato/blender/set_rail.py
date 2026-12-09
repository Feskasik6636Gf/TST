# Countryside railway with a detailed 1890s steam locomotive, tender and post wagon. Exec'd after core.py.
# The train runs along +X: TRAIN_X(f) = X0 + SPEED * f / 30. Wheels roll, coupling/connecting rods follow the crank pins,
# smoke puffs leave the chimney and stay in the world (rising, swelling).
import random
rnd = random.Random(11)
N_FR = globals().get("N_FR", 108); X0 = globals().get("X0", -20.0); SPEED = globals().get("SPEED", 9.0)
FR = range(1, N_FR + 1)
tx = lambda f: X0 + SPEED * (f - 1) / 30.0

GREEN = flat("#2f5a3a", 0.45); BLACK = flat("#1d1b22", 0.55); BRASS = flat("#d9a441", 0.25); RED = flat("#a8322e", 0.5)
WHITE = flat("#efe6d6", 0.5); STEEL = flat("#44474f", 0.3); MAROON = flat("#7a2b32", 0.55); GOLD = flat("#e0b64a", 0.3)
WOODM = flat("#6a4224", 0.75); COAL = flat("#17151a", 0.9); LAMP = flat("#fff0b0", 0.3, emit=6.0)

TRAIN = bpy.data.objects.new("TRAIN", None); sc.collection.objects.link(TRAIN)
def P(o, parent=None):
    o.parent = parent or TRAIN; return o
def bx(size, loc, m, rot=(0, 0, 0), bevel=0.0, parent=None):
    o = boxo(size, (0, 0, 0), m, bevel=bevel); o.location = loc; o.rotation_euler = rot; return P(o, parent)
def cy(r, h, loc, m, rot=(0, 0, 0), verts=32, parent=None):
    o = cylo(r, h, (0, 0, 0), m, verts=verts); o.location = loc; o.rotation_euler = rot; return P(o, parent)
AX = (math.radians(90), 0, 0)   # cylinder axis along Y (wheels, axles)
XX = (0, math.radians(90), 0)   # cylinder axis along X (boiler)

def lathe_obj(profile, loc, m, parent=None, segs=40):
    """Revolve [(r, z), ...] around Z."""
    import bmesh
    me = bpy.data.meshes.new("lathe"); bm = bmesh.new(); rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(t * math.tau / segs), r * math.sin(t * math.tau / segs), z)) for t in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for t in range(segs): bm.faces.new([a[t], a[(t + 1) % segs], b[(t + 1) % segs], b[t]])
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("lathe", me); sc.collection.objects.link(o); o.data.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    o.location = loc; return P(o, parent)

def wheel(r, loc, spokes=12, color=RED, crank=None, parent=None):
    """Spoked wheel in the XZ plane (axis Y). Returns the spinning empty and the crank-pin radius."""
    w = bpy.data.objects.new("wheel", None); sc.collection.objects.link(w); w.location = loc; P(w, parent)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.93, minor_radius=r * 0.075, major_segments=48, minor_segments=10, rotation=AX); o = bpy.context.object; o.data.materials.append(STEEL); P(o, w); o.location = (0, 0, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.82, minor_radius=r * 0.05, major_segments=48, minor_segments=8, rotation=AX); o = bpy.context.object; o.data.materials.append(color); P(o, w); o.location = (0, 0, 0)
    for i in range(spokes):
        a = i / spokes * math.tau; o = bx((r * 0.06, r * 0.05, r * 0.8), (math.sin(a) * r * 0.42, 0, math.cos(a) * r * 0.42), color, rot=(0, a, 0), parent=w)
    cy(r * 0.17, r * 0.16, (0, 0, 0), color, AX, 20, parent=w); cy(r * 0.08, r * 0.2, (0, -0.02, 0), BRASS, AX, 12, parent=w)
    if crank:
        o = bx((r * 0.55, r * 0.08, r * 0.28), (0, -0.01, -r * 0.55), color, parent=w)   # counterweight
        cy(r * 0.07, r * 0.18, (0, -0.06, crank), STEEL, AX, 12, parent=w)              # crank pin
    return w

def spin(w, r, phase=0.0):
    keyed(w, "rotation_euler", [(f, (0, phase + SPEED * (f - 1) / 30.0 / r, 0)) for f in (1, N_FR)], interp="LINEAR")

def buffers(x, side_parent=None, beam=RED):
    bx((0.12, 2.3, 0.35), (x, 0, 1.05), beam, bevel=0.02)
    for sy in (-0.8, 0.8):
        cy(0.08, 0.35, (x + math.copysign(0.2, x), sy, 1.05), STEEL, XX, 16)
        cy(0.19, 0.05, (x + math.copysign(0.38, x), sy, 1.05), STEEL, XX, 24)

# ---------------- locomotive (local x: -5 .. +5) ----------------
bx((9.6, 1.3, 0.35), (0, 0, 1.0), RED, bevel=0.02)                      # frame
for sy in (-1.05, 1.05): bx((7.4, 0.5, 0.04), (0.3, sy, 1.42), BLACK)   # running boards
cy(0.78, 5.2, (0.9, 0, 2.15), GREEN, XX, 48)                             # boiler
for x in (-1.3, -0.4, 0.5, 1.4, 2.3, 3.2): cy(0.8, 0.07, (x, 0, 2.15), BRASS, XX, 48)   # brass bands
cy(0.82, 1.1, (4.0, 0, 2.15), BLACK, XX, 48)                             # smokebox
cy(0.7, 0.06, (4.57, 0, 2.15), BLACK, XX, 48); cy(0.12, 0.05, (4.62, 0, 2.15), BRASS, XX, 16)   # door + handle
bx((0.04, 0.5, 0.16), (4.6, 0, 1.75), BRASS);
lathe_obj([(0.26, 0), (0.24, 0.5), (0.26, 0.9), (0.42, 1.05), (0.44, 1.12), (0.4, 1.14)], (4.0, 0, 2.85), BLACK)   # flared chimney
lathe_obj([(0.42, 1.12), (0.45, 1.13), (0.45, 1.16), (0.4, 1.17)], (4.0, 0, 2.85), BRASS)
lathe_obj([(0.42, 0), (0.42, 0.18), (0.38, 0.32), (0.28, 0.45), (0.12, 0.52), (0.0, 0.53)], (1.3, 0, 2.82), BRASS)   # steam dome
lathe_obj([(0.3, 0), (0.3, 0.12), (0.26, 0.24), (0.15, 0.32), (0.0, 0.34)], (2.8, 0, 2.86), GREEN)                   # sand dome
for dx in (-0.08, 0.08): cy(0.05, 0.3, (-0.1 + dx * 2, 0, 3.05), BRASS, verts=12)   # safety valves
cy(0.04, 0.35, (0.4, 0, 3.1), BRASS, verts=12); lathe_obj([(0.06, 0), (0.07, 0.12), (0.03, 0.2), (0, 0.21)], (0.4, 0, 3.27), BRASS)   # whistle
# cab
CAB_X = -3.4
for sy in (-0.98, 0.98): bx((1.8, 0.08, 1.7), (CAB_X, sy, 2.25), GREEN, bevel=0.01)
bx((0.08, 2.0, 1.9), (CAB_X + 0.9, 0, 2.35), GREEN)
for sy in (-0.5, 0.5):
    cy(0.22, 0.1, (CAB_X + 0.95, sy, 2.65), flat("#cfe8ff", 0.1, emit=0.6), XX, 24); cy(0.25, 0.06, (CAB_X + 0.98, sy, 2.65), BRASS, XX, 24)
for sy in (-1.0, 1.0): bx((0.9, 0.06, 0.6), (CAB_X - 0.1, sy, 2.65), flat("#141017", 0.9))   # side window openings
o = cy(1.25, 2.4, (CAB_X, 0, 3.05), BLACK, XX, 48); o.scale = (0.22, 0.9, 1.0)  # local X = world Z after the Y-rotation                       # curved roof
for sy in (-0.98, 0.98): bx((1.78, 0.02, 0.05), (CAB_X, sy * 1.01, 1.55), GOLD)                 # lining
for sy in (-1.15, 1.15):
    for x in (-1.6, 0.0, 1.6, 3.2): cy(0.025, 0.18, (x, sy, 2.5), BRASS, verts=8)
    cy(0.02, 4.9, (0.8, sy, 2.6), BRASS, XX, 8)                                                     # handrails
# cylinders + steam chest
for sy in (-1.0, 1.0):
    cy(0.34, 1.2, (3.4, sy, 1.15), BLACK, XX, 32); cy(0.36, 0.06, (2.8, sy, 1.15), BRASS, XX, 32); cy(0.36, 0.06, (4.0, sy, 1.15), BRASS, XX, 32)
    bx((1.0, 0.1, 0.06), (1.8, sy * 1.05, 1.15), STEEL)                                             # slide bar
buffers(4.9); buffers(-4.4)
for sy in (-0.65, 0.65):
    bx((0.25, 0.22, 0.32), (4.75, sy, 1.55), BLACK, bevel=0.02); bx((0.05, 0.16, 0.2), (4.88, sy, 1.55), LAMP)
    lp = light("POINT", (0, 0, 0), 40, (1, 0.85, 0.5), 0.05); lp.parent = TRAIN; lp.location = (5.0, sy, 1.55)
# wheels: leading bogie (2 small) + two big coupled drivers
DR = 0.92; CRANK = 0.34
wheels = []
for x in (3.6, 2.6):
    for sy in (-0.9, 0.9): w = wheel(0.46, (x, sy, 0.46), 10, RED, parent=TRAIN); spin(w, 0.46); wheels.append(w)
DRIVERS = (0.9, -1.15)
for x in DRIVERS:
    for sy in (-0.95, 0.95):
        w = wheel(DR, (x, sy, DR), 14, RED, crank=CRANK, parent=TRAIN); spin(w, DR, 0.0 if sy < 0 else math.pi / 2); wheels.append(w)
# coupling rod and connecting rod (near side y<0): keyed per frame from the crank angle
crod = bx((DRIVERS[0] - DRIVERS[1] + 0.25, 0.06, 0.12), (0, -1.1, DR), STEEL)
L_CON = 2.3
conr = bx((L_CON, 0.06, 0.1), (0, -1.12, DR), STEEL)
head = bx((0.25, 0.1, 0.18), (0, -1.05, DR), BRASS)
for f in FR:
    a = SPEED * (f - 1) / 30.0 / DR
    px, pz = math.sin(a) * CRANK, -math.cos(a) * CRANK            # crank pin offset (matches the counterweight opposite)
    crod.location = ((DRIVERS[0] + DRIVERS[1]) / 2 + px, -1.1, DR + pz); crod.keyframe_insert("location", frame=f)
    cx_ = DRIVERS[0] + px; cz_ = DR + pz
    hx = cx_ + math.sqrt(max(0.01, L_CON ** 2 - (cz_ - 1.15) ** 2))   # crosshead slides at cylinder height
    conr.location = ((cx_ + hx) / 2, -1.13, (cz_ + 1.15) / 2); conr.rotation_euler = (0, math.atan2(cz_ - 1.15, hx - cx_), 0)
    conr.keyframe_insert("location", frame=f); conr.keyframe_insert("rotation_euler", frame=f)
    head.location = (hx, -1.06, 1.15); head.keyframe_insert("location", frame=f)
for ob in (crod, conr, head):
    for fc in fcurves_of(ob):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

# ---------------- tender (local x: -9.8 .. -5.2) ----------------
TX = -7.5
bx((4.6, 1.3, 0.3), (TX, 0, 0.95), RED, bevel=0.02)
bx((4.4, 2.1, 1.3), (TX, 0, 1.75), GREEN, bevel=0.03)
for sy in (-1.06, 1.06):
    bx((4.0, 0.02, 0.05), (TX, sy, 1.3), GOLD); bx((4.0, 0.02, 0.05), (TX, sy, 2.2), GOLD); bx((0.05, 0.02, 0.9), (TX - 2.0, sy, 1.75), GOLD); bx((0.05, 0.02, 0.9), (TX + 2.0, sy, 1.75), GOLD)
import bmesh
for i in range(9):   # coal heap
    bpy.ops.mesh.primitive_ico_sphere_add(radius=rnd.uniform(0.35, 0.6), subdivisions=1, location=(0, 0, 0))
    o = bpy.context.object; o.scale = (1, 1, 0.55); o.data.materials.append(COAL); P(o); o.location = (TX + 1.2 - i * 0.35, rnd.uniform(-0.5, 0.5), 2.45 + rnd.uniform(0, 0.1))
for x in (TX + 1.5, TX, TX - 1.5):
    for sy in (-0.9, 0.9): w = wheel(0.5, (x, sy, 0.5), 10, RED, parent=TRAIN); spin(w, 0.5); wheels.append(w)
buffers(TX - 2.4)

# ---------------- post wagon (local x: -19.8 .. -10.6) ----------------
WX = -15.2
bx((9.0, 1.4, 0.3), (WX, 0, 0.95), BLACK, bevel=0.02)
bx((8.8, 2.3, 2.1), (WX, 0, 2.15), MAROON, bevel=0.02)
for i in range(22):   # vertical planks
    x = WX - 4.2 + i * 0.4
    for sy in (-1.16, 1.16): bx((0.03, 0.02, 2.0), (x, sy, 2.15), flat("#5e1f26", 0.6))
for sy in (-1.17, 1.17):
    bx((8.8, 0.03, 0.06), (WX, sy, 3.12), GOLD); bx((8.8, 0.03, 0.06), (WX, sy, 1.18), GOLD)
    for x in (WX - 3.4, WX - 2.2, WX + 2.2, WX + 3.4):
        bx((0.7, 0.03, 0.6), (x, sy * 1.005, 2.55), flat("#6f8fae", 0.15, emit=0.08)); bx((0.8, 0.035, 0.7), (x, sy * 1.0, 2.55), GOLD)
    bx((1.2, 0.04, 1.12), (WX, sy * 1.01, 1.8), flat("#5e1f26", 0.55), bevel=0.01)   # sliding door (below the sign: the old 1.8 m door covered it)
o = cy(1.6, 9.0, (WX, 0, 3.12), flat("#3a3a44", 0.6), XX, 48); o.scale = (0.22, 0.78, 1.0)
for x in (WX - 3, WX, WX + 3): cy(0.12, 0.25, (x, 0, 3.55), flat("#3a3a44", 0.6), verts=12)   # roof ventilators
SIGN = picture(os.path.join(TEX, "post.png"), (0, 0, 0), (2.3, 0.72), rot=(math.radians(90), 0, 0), name="postsign", emit=0.25); P(SIGN); SIGN.location = (WX, -1.24, 2.78)
for x in (WX - 3.0, WX + 3.0):
    for sy in (-0.9, 0.9): w = wheel(0.5, (x, sy, 0.5), 10, BLACK, parent=TRAIN); spin(w, 0.5); wheels.append(w)
buffers(WX + 4.6, beam=BLACK); buffers(WX - 4.6, beam=BLACK)
for x in (WX - 4.1, WX + 4.1): bx((0.5, 0.25, 0.05), (x, -1.15, 0.75), STEEL)   # steps

keyed(TRAIN, "location", [(f, (tx(f), 0, 0.18)) for f in (1, N_FR)], interp="LINEAR")

# ---------------- smoke: puffs born at the chimney every 3 frames, then left behind in the world ----------------
SMOKE = flat("#eeeae4", 0.9, emit=0.15)
for k, f0 in enumerate(range(-45, N_FR, 3)):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.5, subdivisions=3, location=(0, 0, 0)); p = bpy.context.object; p.data.materials.append(SMOKE); bpy.ops.object.shade_smooth()
    cx0, ry = tx(f0) + 4.0, rnd.uniform(-0.3, 0.3)
    pos = lambda f: (cx0 - 1.0 * (f - f0) / 30.0, ry + 0.5 * (f - f0) / 30.0, 4.4 + 2.2 * (f - f0) / 30.0)
    keyed(p, "location", [(1, pos(1)), (N_FR, pos(N_FR))], interp="LINEAR")
    sz = lambda f: 0.0 if f < f0 else 0.6 + 1.8 * (f - f0) / 30.0
    fr = [1, N_FR] if f0 < 1 else sorted(set([1, max(1, f0 - 1), f0, N_FR]))
    keyed(p, "scale", [(f, (sz(f),) * 3) for f in fr], interp="LINEAR")

# ---------------- track, landscape ----------------
TRACK0, TRACK1 = -80, 80
o = boxo((TRACK1 - TRACK0, 3.4, 0.25), ((TRACK0 + TRACK1) / 2, 0, 0.0), flat("#8d8378", 0.95))
for x in range(TRACK0, TRACK1):
    for k in (0.0, 0.6):
        boxo((0.22, 2.5, 0.12), (x + k + 0.15, 0, 0.18), flat("#5a3a22", 0.85))
for sy in (-0.72, 0.72):
    boxo((TRACK1 - TRACK0, 0.07, 0.12), ((TRACK0 + TRACK1) / 2, sy, 0.3), STEEL)
def grass(nt, bsdf):
    tc = nt.nodes.new("ShaderNodeTexCoord"); ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.08; nt.links.new(tc.outputs["Object"], ns.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = hexc("#5f9e3a"); rp.color_ramp.elements[1].color = hexc("#9ccc5a"); nt.links.new(ns.outputs["Fac"], rp.inputs[0])
    nt.links.new(rp.outputs[0], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.95
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.05)); bpy.context.object.data.materials.append(tex_mat("grass", grass))
FIELDS = ["#e3c25a", "#d4a94a", "#8a5a32", "#7fb34a", "#e8d27a"]
for i in range(26):   # field patches with furrow stripes, beyond the near verge
    x = rnd.uniform(-70, 70); y = rnd.choice([1, -1]) * rnd.uniform(9, 60)
    boxo((rnd.uniform(10, 22), rnd.uniform(6, 14), 0.04), (x, y, 0.0), flat(rnd.choice(FIELDS), 0.95), rot=(0, 0, rnd.uniform(-0.15, 0.15)))
for i in range(12):   # rolling hills
    bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(25, 45), location=(rnd.uniform(-120, 120), rnd.uniform(70, 140), -rnd.uniform(14, 26)))
    o = bpy.context.object; o.scale = (1.4, 0.8, 0.5); o.data.materials.append(flat(rnd.choice(["#6faa4a", "#7fb85a", "#5e9a42"]), 0.95)); bpy.ops.object.shade_smooth()
def tree_(x, y, s):
    cylo(0.18 * s, 2.2 * s, (x, y, 1.1 * s), flat("#6a4224", 0.8), verts=10)
    for dx, dz, r in ((0, 3.0, 1.4), (0.7, 2.5, 1.0), (-0.7, 2.6, 1.05), (0.1, 3.8, 0.9)):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r * s, subdivisions=2, location=(x + dx * s, y, dz * s)); o = bpy.context.object
        o.data.materials.append(flat(rnd.choice(["#4f9a3c", "#6cb84a", "#3f8a34"]), 0.75)); bpy.ops.object.shade_smooth()
for i in range(30):
    x = rnd.uniform(-60, 60); y = rnd.choice([1, -1]) * rnd.uniform(7, 45)
    if -9 < y < -4 and -20 < x < 5: continue   # keep the camera side clear
    tree_(x, y, rnd.uniform(0.8, 1.4))
for i, x in enumerate(range(-70, 70, 22)):   # telegraph poles on the far side, with wires
    cylo(0.1, 6.5, (x, 3.4, 3.25), flat("#6a4224", 0.8), verts=10); boxo((1.4, 0.1, 0.1), (x, 3.4, 6.2), flat("#6a4224", 0.8))
for z in (6.25, 5.9):
    boxo((140, 0.02, 0.02), (0, 3.4, z), flat("#2b2a33", 0.5))
for i in range(10):   # clouds
    cx, cy_, cz = rnd.uniform(-90, 90), rnd.uniform(60, 160), rnd.uniform(25, 45)
    for j in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=rnd.uniform(4, 8), subdivisions=2, location=(cx + j * 5, cy_, cz + rnd.uniform(-1, 2)))
        o = bpy.context.object; o.scale = (1.3, 1, 0.6); o.data.materials.append(flat("#ffffff", 0.9, emit=0.6)); bpy.ops.object.shade_smooth()

# ---------------- light: warm afternoon sun from behind-left, blue sky ----------------
set_world("#7fb8f0", 0.5)
SUN = light("SUN", (0, 0, 30), 4.0, (1.0, 0.86, 0.66), rot=(math.radians(62), 0, math.radians(-40))); SUN.data.angle = math.radians(1.5)
