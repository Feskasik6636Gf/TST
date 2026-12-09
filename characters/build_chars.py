# 3D toon lineup of 4 characters. Run: blender -b -P build_chars.py   (env RES_X, RES_Y, SAMPLES)
import bpy, os, math
from mathutils import Vector

OUT = os.environ.get("OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
LINE = (0.10, 0.06, 0.04, 1)

# ---------- materials ----------
_m = {}
def toon(name, rgb):
    if name in _m: return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2 = nt.nodes.new("ShaderNodeShaderToRGB")
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    e = rp.color_ramp.elements; e[0].position = 0.0; e[0].color = (0.62, 0.58, 0.78, 1)
    e[1].position = 0.38; e[1].color = (0.86, 0.84, 0.92, 1)
    e2 = e.new(0.7); e2.color = (1, 1, 1, 1)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*rgb, 1)
    nt.links.new(df.outputs[0], s2.inputs[0]); nt.links.new(s2.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0]); _m[name] = m; return m

def outline_mat():
    if "line" in _m: return _m["line"]
    m = bpy.data.materials.new("line"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = LINE; nt.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = True; _m["line"] = m; return m

# ---------- primitives ----------
parts = []
def _fin(o, mat, smooth=True):
    o.data.materials.append(toon(*mat))
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def ell(c, loc, s, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(c + loc[0], loc[1], loc[2]))
    o = bpy.context.object; o.scale = s; o.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True, rotation=True); return _fin(o, mat)
def limb(c, a, b, r1, r2, mat):
    a = Vector((c + a[0], a[1], a[2])); b = Vector((c + b[0], b[1], b[2])); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.transform_apply(rotation=True); _fin(o, mat)
    for p, r in ((a, r1), (b, r2)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=r, location=p)
        s = bpy.context.object; _fin(s, mat); bpy.ops.object.select_all(action="DESELECT")
        s.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    return o
def box(c, loc, s, mat, bevel=0.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(c + loc[0], loc[1], loc[2]))
    o = bpy.context.object; o.scale = s; o.rotation_euler = rot
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 4
    bpy.ops.object.modifier_apply(modifier="b"); return _fin(o, mat)
def eye(c, x, y, z, r, col=(0.05, 0.03, 0.03), white=False):
    if white: ell(c, (x, y, z), (r * 1.5, r * .8, r * 1.15), ("white", (1, 1, 1)))
    ell(c, (x, y - (r * .5 if white else 0), z), (r, r * .8, r * 1.1), ("eye" + str(col), col))
def face(c, hz, hr, skin, brow, mouth=True):
    ell(c, (0, -hr * 1.0, hz - 0.02), (hr * .12, hr * .16, hr * .2), skin)       # nose
    for sx in (-1, 1):
        ell(c, (sx * hr * 1.0, 0, hz - 0.01), (hr * .12, hr * .18, hr * .24), skin)  # ears
    if mouth: ell(c, (0, -hr * .92, hz - hr * .52), (hr * .26, hr * .06, hr * .05), ("mouth", (.35, .15, .12)))

SK1=("skin1",(.93,.79,.66)); SK2=("skin2",(.95,.66,.5)); SK3=("skin3",(.45,.27,.18)); SK4=("skin4",(.95,.82,.72))
WH=("white",(.95,.95,.97)); BL=("blue",(.17,.36,.82)); DK=("dark",(.17,.18,.25))

# ---------- 1. thin, long black hair ----------
def thin(c):
    TEAL=("teal",(.45,.82,.74)); HAIR=("hair1",(.07,.07,.1)); SL=("slip",(.2,.22,.35))
    for s in (-1, 1):
        limb(c,(s*.09,0,.97),(s*.095,0,.5),.055,.04,SK1); limb(c,(s*.095,0,.5),(s*.10,0,.1),.04,.032,SK1)
        limb(c,(s*.09,0,.98),(s*.1,0,.42),.13,.125,DK)
        ell(c,(s*.10,-.06,.045),(.05,.12,.035),SL)
        limb(c,(s*.20,0,1.52),(s*.235,0,1.22),.036,.03,SK1); limb(c,(s*.235,0,1.22),(s*.25,0,.99),.03,.026,SK1)
        ell(c,(s*.25,0,.94),(.03,.025,.065),SK1)
    ell(c,(0,0,.99),(.14,.09,.1),DK); ell(c,(0,0,1.16),(.125,.08,.17),TEAL); ell(c,(0,0,1.4),(.15,.09,.2),TEAL)
    limb(c,(0,0,1.6),(0,0,1.72),.03,.028,SK1)
    ell(c,(0,0,1.83),(.095,.1,.12),SK1); face(c,1.83,.1,SK1,HAIR)
    ell(c,(0,.015,1.87),(.105,.11,.11),HAIR); ell(c,(-.045,-.075,1.86),(.06,.04,.07),HAIR,(0,0,.3))
    limb(c,(.05,.09,1.84),(.08,.13,1.55),.045,.028,HAIR)
    eye(c,.04,-.096,1.83,.012)

# ---------- 2. strongman ----------
def strong(c):
    HAIR=("hair2",(.77,.31,.16)); BRD=("beard",(.68,.22,.12)); BR=("belt",(.48,.29,.17)); GD=("gold",(.95,.78,.22))
    for s in (-1, 1):
        limb(c,(s*.14,0,.95),(s*.15,0,.5),.13,.095,SK2); limb(c,(s*.15,0,.5),(s*.15,0,.13),.095,.07,SK2)
        limb(c,(s*.15,0,.2),(s*.15,0,.1),.078,.075,WH)
        ell(c,(s*.15,-.07,.065),(.085,.18,.07),WH)
        limb(c,(s*.14,0,.96),(s*.15,0,.64),.16,.15,BL); limb(c,(s*.15,0,.645),(s*.15,0,.62),.152,.152,WH)
        ell(c,(s*.37,0,1.52),(.14,.13,.14),SK2)
        limb(c,(s*.38,0,1.5),(s*.46,0,1.22),.13,.095,SK2); limb(c,(s*.46,0,1.22),(s*.45,0,.93),.095,.078,SK2)
        ell(c,(s*.43,-.03,1.36),(.11,.1,.15),SK2)
        limb(c,(s*.45,0,.95),(s*.445,0,.9),.088,.088,GD)
        ell(c,(s*.445,0,.82),(.095,.09,.105),WH)
    ell(c,(0,0,.98),(.3,.17,.15),BL); ell(c,(0,0,1.14),(.23,.15,.2),BL); ell(c,(0,0,1.4),(.31,.17,.26),BL)
    ell(c,(0,-.07,1.56),(.15,.1,.1),SK2)
    ell(c,(0,0,1.04),(.31,.19,.06),BR); ell(c,(0,-.19,1.04),(.045,.02,.045),("buckle",(.85,.83,.78)))
    limb(c,(0,0,1.58),(0,0,1.71),.1,.09,SK2)
    ell(c,(0,0,1.81),(.13,.125,.14),SK2); face(c,1.81,.13,SK2,HAIR,mouth=False)
    ell(c,(0,-.045,1.72),(.125,.11,.09),BRD)
    box(c,(0,0,1.955),(.25,.24,.1),HAIR,.025)
    ell(c,(0,-.128,1.716),(.045,.012,.014),("mouth",(.35,.15,.12)))
    for sx in (-1, 1):
        eye(c,sx*.048,-.12,1.84,.015); box(c,(sx*.05,-.12,1.88),(.06,.015,.014),HAIR,.005,(0,0,sx*.25))

# ---------- 3. long arms, bald ----------
def longarm(c):
    GR=("green",(.18,.55,.3)); TR=("trim",(.24,.63,.38))
    for s in (-1, 1):
        limb(c,(s*.09,0,.97),(s*.1,0,.13),.105,.065,GR)
        limb(c,(s*.1,0,.22),(s*.1,0,.12),.062,.06,WH); ell(c,(s*.1,-.05,.1),(.065,.14,.1),WH)
        ell(c,(s*.27,0,1.53),(.14,.12,.15),SK3)
        limb(c,(s*.28,0,1.5),(s*.33,0,1.15),.115,.085,SK3); limb(c,(s*.33,0,1.15),(s*.3,0,.8),.085,.055,SK3)
        ell(c,(s*.3,0,.7),(.05,.04,.1),SK3)
    ell(c,(0,0,.99),(.14,.09,.1),GR); ell(c,(0,0,1.15),(.135,.09,.17),WH)
    ell(c,(0,0,1.4),(.17,.1,.22),SK3); ell(c,(.02,-.005,1.38),(.16,.105,.2),WH)
    ell(c,(.08,0,1.56),(.09,.1,.035),TR,(0,0,-.3))
    limb(c,(0,0,1.6),(0,0,1.72),.05,.045,SK3)
    ell(c,(0,0,1.81),(.095,.1,.125),SK3); face(c,1.81,.1,SK3,SK3)
    for sx in (-1, 1):
        eye(c,sx*.04,-.098,1.83,.012,(.03,.02,.02)); box(c,(sx*.042,-.1,1.865),(.045,.01,.01),("brow3",(.15,.09,.06)),.004)

# ---------- 4. blonde, red-white jacket ----------
def blond(c):
    GLD=("gold",(.95,.78,.22)); RED=("red",(.85,.2,.2)); BK=("black",(.1,.1,.14)); HAIR=("hair4",(.93,.84,.55))
    for s, (ky, ay, az) in ((-1, (-.1, -.16, .1)), (1, (.06, .12, .16))):
        limb(c,(s*.085,0,.97),(s*.09,ky,.55),.07,.052,BK); limb(c,(s*.09,ky,.55),(s*.1,ay,az),.052,.04,BK)
        limb(c,(s*.145,ky*.1,.95),(s*.15,ky,.55),.012,.012,WH)
        ell(c,(s*.1,ay-.05,az-.04),(.05,.12,.035),GLD)
        ell(c,(s*.24,0,1.54),(.1,.1,.09),RED)
        limb(c,(s*.23,0,1.5),(s*.27,0,1.24),.065,.052,WH); limb(c,(s*.27,0,1.24),(s*.27,0,1.02),.052,.046,WH)
        limb(c,(s*.27,0,1.04),(s*.27,0,1.0),.05,.05,RED); ell(c,(s*.27,0,.95),(.03,.025,.06),SK4)
    ell(c,(0,0,1.0),(.145,.1,.1),BK); ell(c,(0,0,1.18),(.13,.09,.17),WH); ell(c,(0,0,1.4),(.16,.095,.2),RED)
    ell(c,(0,0,1.05),(.145,.1,.03),RED); ell(c,(0,-.093,1.2),(.006,.003,.17),("zip",(.4,.4,.45)))
    limb(c,(0,0,1.62),(0,0,1.73),.03,.028,SK4)
    ell(c,(0,0,1.84),(.09,.095,.115),SK4); face(c,1.84,.095,SK4,HAIR)
    ell(c,(0,.01,1.89),(.098,.1,.1),HAIR); ell(c,(0,-.025,1.99),(.09,.11,.07),HAIR,(-.4,0,0))
    for sx in (-1, 1):
        eye(c,sx*.037,-.092,1.84,.015,(.45,.35,.8),white=True); box(c,(sx*.04,-.095,1.885),(.045,.01,.01),HAIR,.004,(0,0,sx*.2))

for c, f in ((-2.5, thin), (-0.85, strong), (0.85, longarm), (2.5, blond)): f(c)

# ---------- outline (inverted hull) ----------
ol = outline_mat()
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    o.data.materials.append(ol)
    m = o.modifiers.new("outline", "SOLIDIFY"); m.thickness = 0.014; m.offset = 1
    m.use_flip_normals = True; m.material_offset = 1; m.use_rim = False

# ---------- environment ----------
def plane(loc, size, rot, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object
    o.scale = size; o.rotation_euler = rot; o.data.materials.append(mat); return o
plane((0, 0, 0), (60, 40, 1), (0, 0, 0), toon("grass", (.33, .62, .2)))
sky = bpy.data.materials.new("sky"); sky.use_nodes = True; nt = sky.node_tree; nt.nodes.clear()
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e_ = nt.nodes.new("ShaderNodeEmission")
tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); r_ = nt.nodes.new("ShaderNodeValToRGB")
r_.color_ramp.elements[0].position = 0.15; r_.color_ramp.elements[0].color = (.93, .82, .6, 1)
r_.color_ramp.elements[1].position = 0.7; r_.color_ramp.elements[1].color = (.58, .66, .8, 1)
nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs[1], r_.inputs[0])
nt.links.new(r_.outputs[0], e_.inputs[0]); nt.links.new(e_.outputs[0], o_.inputs[0])
plane((0, 14, 9), (80, 20, 1), (math.radians(90), 0, 0), sky)
plane((0, 13.8, .9), (80, 1.8, 1), (math.radians(90), 0, 0), toon("wall", (.78, .8, .86)))
bpy.ops.mesh.primitive_cube_add(size=1, location=(6, 12, 1.8)); st = bpy.context.object; st.scale = (7, 1, 2.2)
st.data.materials.append(toon("stand", (.38, .45, .68)))

# ---------- light / camera / render ----------
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(55), math.radians(10), math.radians(-35))); sun = bpy.context.object
sun.data.energy = 3.2; sun.data.angle = math.radians(6)
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .78, .9, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.9; sc.world = w
bpy.ops.object.camera_add(location=(0, -10, 1.0), rotation=(math.radians(90), 0, 0)); cam = bpy.context.object
cam.data.lens = 50; sc.camera = cam
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.eevee.taa_render_samples = int(os.environ.get("SAMPLES", 48))
if hasattr(sc.eevee, "use_soft_shadows"): sc.eevee.use_soft_shadows = True
sc.render.resolution_x = int(os.environ.get("RES_X", 1920)); sc.render.resolution_y = int(os.environ.get("RES_Y", 1080))
sc.view_settings.view_transform = "Standard"
sc.render.filepath = os.path.join(OUT, "lineup_3d_v1.png")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "lineup_3d_v1.blend"))
bpy.ops.render.render(write_still=True)
print("DONE", sc.render.filepath)
