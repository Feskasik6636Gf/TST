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
def kind_of(n):
    if n.startswith("skin"): return "skin"
    if n.startswith(("hair", "beard", "brow")): return "hair"
    if n in ("belt", "slip", "gold", "buckle"): return "leather" if n != "gold" and n != "buckle" else "metal"
    if n in ("eye", "mouth", "zip") or n.startswith("eye"): return "plain"
    if n in ("grass",): return "grass"
    return "cloth"
def shadow_of(rgb, k):
    r, g, b = rgb
    t = (0.55, 0.25, 0.35) if k == "skin" else (0.25, 0.3, 0.6)          # warm skin shadow, cool cloth shadow
    return tuple(max(0, min(1, c * 0.45 + t[i] * 0.22)) for i, c in enumerate((r * .8, g * .75, b * .9)))
def toon(name, rgb):
    if name in _m: return _m[name]
    k = kind_of(name)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); em = N("ShaderNodeEmission")
    df = N("ShaderNodeBsdfDiffuse"); s2 = N("ShaderNodeShaderToRGB")
    tc = N("ShaderNodeTexCoord")
    # --- relief (bump) ---
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = {"skin": 90, "cloth": 38, "hair": 25, "leather": 55, "metal": 8, "grass": 90, "plain": 5}[k]
    nz.inputs["Detail"].default_value = 8; L(tc.outputs["Object"], nz.inputs["Vector"])
    hgt = nz.outputs["Fac"]
    if k in ("cloth", "hair", "grass"):
        wv = N("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = {"cloth": 220, "hair": 70, "grass": 40}[k]
        wv.inputs["Distortion"].default_value = 6; L(tc.outputs["Object"], wv.inputs["Vector"])
        mh = N("ShaderNodeMath"); mh.operation = "ADD"; L(nz.outputs["Fac"], mh.inputs[0]); L(wv.outputs["Fac"], mh.inputs[1]); hgt = mh.outputs[0]
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = {"skin": .04, "cloth": .12, "hair": .15, "leather": .15, "metal": .02, "grass": .1, "plain": 0}[k]
    bp.inputs["Distance"].default_value = 0.02; L(hgt, bp.inputs["Height"]); L(bp.outputs["Normal"], df.inputs["Normal"])
    L(df.outputs[0], s2.inputs[0])
    # --- bands: shadow / base / highlight ---
    def ramp(stops):
        r = N("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"
        for i, (p, v) in enumerate(stops):
            e = r.color_ramp.elements[i] if i < 2 else r.color_ramp.elements.new(p)
            e.position = p; e.color = (v, v, v, 1)
        return r
    rA = ramp([(0.0, 0.0), (0.30, 0.55), (0.55, 1.0)]); rB = ramp([(0.0, 0.0), (0.93, 1.0)])
    L(s2.outputs[0], rA.inputs[0]); L(s2.outputs[0], rB.inputs[0])
    def mix(fac, ca, cb, blend="MIX"):
        x = N("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = blend
        for idx, v in ((6, ca), (7, cb)):
            if isinstance(v, tuple): x.inputs[idx].default_value = (*v, 1)
            else: L(v, x.inputs[idx])
        if isinstance(fac, float): x.inputs[0].default_value = fac
        else: L(fac, x.inputs[0])
        return x.outputs[2]
    # colour variation (texture)
    vr = N("ShaderNodeTexNoise"); vr.inputs["Scale"].default_value = 6; L(tc.outputs["Object"], vr.inputs["Vector"])
    base = mix(vr.outputs["Fac"], rgb, tuple(c * 0.86 for c in rgb))
    shad = shadow_of(rgb, k)
    col = mix(rA.outputs[0], shad, base)
    lit = tuple(min(1, c * 1.18 + 0.07) for c in rgb)
    hi = mix(rB.outputs[0], col, lit)
    # rim light (facing ratio) only on lit side
    lw = N("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
    rr = ramp([(0.0, 0.0), (0.55, 1.0)]); L(lw.outputs["Fresnel"], rr.inputs[0])
    msk = N("ShaderNodeMath"); msk.operation = "MULTIPLY"; L(rr.outputs[0], msk.inputs[0]); L(rA.outputs[0], msk.inputs[1])
    fin = mix(msk.outputs[0], hi, (1.0, 0.82, 0.6), "MIX") if k not in ("grass",) else hi
    L(fin, em.inputs[0]); L(em.outputs[0], out.inputs[0]); _m[name] = m; return m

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
def chain(c, pts, mat, dx=0.0):
    """pts: [(z, rx, ry)] ellipsoids joined into ONE smooth mesh (no seams/outline lines)"""
    objs = [ell(c + dx, (0, 0, z), (rx, ry, abs(pts[min(i + 1, len(pts) - 1)][0] - pts[max(i - 1, 0)][0]) * .62 + .02), mat) for i, (z, rx, ry) in enumerate(pts)]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); return objs[0]
def head(c, hz, rx, ry, rz, mat):
    chain_objs = [ell(c, (0, 0, hz), (rx, ry, rz), mat), ell(c, (0, -ry * .1, hz - rz * .5), (rx * .78, ry * .88, rz * .62), mat)]
    bpy.ops.object.select_all(action="DESELECT")
    for o in chain_objs: o.select_set(True)
    bpy.context.view_layer.objects.active = chain_objs[0]; bpy.ops.object.join()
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
        limb(c,(s*.09,0,.98),(s*.1,0,.42),.1,.088,DK)
        ell(c,(s*.10,-.06,.045),(.05,.12,.035),SL)
        limb(c,(s*.20,0,1.52),(s*.235,-.03,1.22),.036,.03,SK1); limb(c,(s*.235,-.03,1.22),(s*.25,-.02,.99),.03,.026,SK1)
        ell(c,(s*.25,0,.94),(.03,.025,.065),SK1)
    ell(c,(0,0,.99),(.14,.09,.1),DK); chain(c,[(1.1,.118,.078),(1.22,.122,.082),(1.34,.142,.088),(1.46,.15,.09)],TEAL)
    limb(c,(0,0,1.6),(0,0,1.72),.03,.028,SK1)
    head(c,1.83,.095,.1,.12,SK1); face(c,1.83,.1,SK1,HAIR)
    ell(c,(0,.015,1.87),(.105,.11,.11),HAIR); ell(c,(-.045,-.075,1.86),(.06,.04,.07),HAIR,(0,0,.3))
    limb(c,(.05,.09,1.84),(.08,.13,1.55),.045,.028,HAIR)
    eye(c,.04,-.096,1.83,.014,white=True); ell(c,(.04,-.097,1.845),(.022,.008,.006),HAIR)

# ---------- 2. strongman ----------
def strong(c):
    HAIR=("hair2",(.77,.31,.16)); BRD=("beard",(.68,.22,.12)); BR=("belt",(.48,.29,.17)); GD=("gold",(.95,.78,.22))
    for s in (-1, 1):
        limb(c,(s*.14,0,.95),(s*.15,0,.5),.13,.095,SK2); limb(c,(s*.15,0,.5),(s*.15,0,.13),.095,.07,SK2)
        limb(c,(s*.15,0,.2),(s*.15,0,.1),.078,.075,WH)
        ell(c,(s*.15,-.07,.065),(.085,.18,.07),WH)
        limb(c,(s*.14,0,.96),(s*.15,0,.64),.16,.15,BL); limb(c,(s*.15,0,.645),(s*.15,0,.62),.152,.152,WH)
        ell(c,(s*.37,0,1.52),(.14,.13,.14),SK2)
        limb(c,(s*.38,0,1.5),(s*.46,-.04,1.22),.13,.095,SK2); limb(c,(s*.46,-.04,1.22),(s*.45,-.02,.93),.095,.078,SK2)
        ell(c,(s*.43,-.03,1.36),(.11,.1,.15),SK2)
        limb(c,(s*.45,0,.95),(s*.445,0,.9),.088,.088,GD)
        ell(c,(s*.445,0,.82),(.095,.09,.105),WH)
    ell(c,(0,0,.98),(.3,.17,.15),BL); chain(c,[(1.08,.22,.15),(1.2,.235,.155),(1.34,.29,.165),(1.48,.31,.17)],BL)
    ell(c,(0,-.07,1.56),(.15,.1,.1),SK2)
    ell(c,(0,0,1.04),(.31,.19,.06),BR); ell(c,(0,-.19,1.04),(.045,.02,.045),("buckle",(.85,.83,.78)))
    limb(c,(0,0,1.58),(0,0,1.71),.1,.09,SK2)
    head(c,1.81,.13,.125,.14,SK2); face(c,1.81,.13,SK2,HAIR,mouth=False)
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
        limb(c,(s*.28,0,1.5),(s*.33,-.04,1.15),.115,.085,SK3); limb(c,(s*.33,-.04,1.15),(s*.3,-.03,.8),.085,.055,SK3)
        ell(c,(s*.3,0,.7),(.05,.04,.1),SK3)
    ell(c,(0,0,.99),(.14,.09,.1),GR); chain(c,[(1.1,.13,.088),(1.24,.14,.09),(1.38,.165,.098),(1.5,.17,.1)],SK3)
    chain(c,[(1.1,.138,.095),(1.22,.142,.097),(1.34,.145,.1),(1.44,.14,.102)],WH,dx=.025)
    ell(c,(.08,0,1.56),(.09,.1,.035),TR,(0,0,-.3))
    limb(c,(0,0,1.6),(0,0,1.72),.05,.045,SK3)
    head(c,1.81,.095,.1,.125,SK3); face(c,1.81,.1,SK3,SK3)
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
        limb(c,(s*.23,0,1.5),(s*.27,-.035,1.24),.065,.052,WH); limb(c,(s*.27,-.035,1.24),(s*.27,-.02,1.02),.052,.046,WH)
        limb(c,(s*.27,0,1.04),(s*.27,0,1.0),.05,.05,RED); ell(c,(s*.27,0,.95),(.03,.025,.06),SK4)
    ell(c,(0,0,1.0),(.145,.1,.1),BK); chain(c,[(1.08,.13,.09),(1.2,.133,.092),(1.3,.14,.094)],WH); chain(c,[(1.36,.15,.096),(1.46,.16,.098),(1.54,.16,.095)],RED)
    ell(c,(0,0,1.05),(.145,.1,.03),RED); ell(c,(0,-.093,1.2),(.006,.003,.17),("zip",(.4,.4,.45)))
    limb(c,(0,0,1.62),(0,0,1.73),.03,.028,SK4)
    head(c,1.84,.09,.095,.115,SK4); face(c,1.84,.095,SK4,HAIR)
    ell(c,(0,.01,1.89),(.098,.1,.1),HAIR); ell(c,(0,-.025,1.99),(.09,.11,.07),HAIR,(-.4,0,0))
    for sx in (-1, 1):
        eye(c,sx*.037,-.092,1.84,.015,(.45,.35,.8),white=True); box(c,(sx*.04,-.095,1.885),(.045,.01,.01),HAIR,.004,(0,0,sx*.2))

for c, f in ((-2.5, thin), (-0.85, strong), (0.85, longarm), (2.5, blond)): f(c)

# ---------- outline (inverted hull) ----------
ol = outline_mat()
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    o.data.materials.append(ol)
    nm = o.data.materials[0].name
    if kind_of(nm) in ("cloth", "leather"):
        ss = o.modifiers.new("sub", "SUBSURF"); ss.levels = 1; ss.render_levels = 1
        tx = bpy.data.textures.get("folds") or bpy.data.textures.new("folds", "CLOUDS"); tx.noise_scale = 0.35; tx.noise_depth = 2
        d = o.modifiers.new("folds", "DISPLACE"); d.texture = tx; d.strength = 0.012; d.mid_level = 0.5
    m = o.modifiers.new("outline", "SOLIDIFY"); m.thickness = 0.014; m.offset = 1
    m.use_flip_normals = True; m.material_offset = 1; m.use_rim = False

# ---------- environment ----------
def plane(loc, size, rot, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object
    o.scale = size; o.rotation_euler = rot; o.data.materials.append(mat); return o
g = plane((0, 0, 0), (80, 50, 1), (0, 0, 0), toon("grass", (.30, .62, .16)))
for i in range(-12, 12):                       # mown stripes
    if i % 2: plane((i * 2.0, 6, 0.002), (2.0, 40, 1), (0, 0, 0), toon("grass2", (.36, .70, .2))).name = "stripe"
for z0 in (-1,):                               # field line
    plane((0, 3.2, 0.004), (80, .12, 1), (0, 0, 0), ("lineW" and toon("white2", (.95, .95, .95))))
for x0 in (-7, 8):                             # rugby posts
    for dx in (-.9, .9): 
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.05, depth=7, location=(x0 + dx, 9, 3.5)); toon_o = bpy.context.object; toon_o.data.materials.append(toon("post", (.95, .95, .98)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.05, depth=1.8, location=(x0, 9, 2.0), rotation=(0, math.radians(90), 0)); bpy.context.object.data.materials.append(toon("post", (.95, .95, .98)))
sky = bpy.data.materials.new("sky"); sky.use_nodes = True; nt = sky.node_tree; nt.nodes.clear()
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e_ = nt.nodes.new("ShaderNodeEmission")
tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); r_ = nt.nodes.new("ShaderNodeValToRGB")
r_.color_ramp.elements[0].position = 0.15; r_.color_ramp.elements[0].color = (.93, .82, .6, 1)
r_.color_ramp.elements[1].position = 0.7; r_.color_ramp.elements[1].color = (.58, .66, .8, 1)
nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs[1], r_.inputs[0])
nt.links.new(r_.outputs[0], e_.inputs[0]); nt.links.new(e_.outputs[0], o_.inputs[0])
plane((0, 14, 9), (80, 20, 1), (math.radians(90), 0, 0), sky)
plane((0, 13.8, .9), (80, 1.8, 1), (math.radians(90), 0, 0), toon("wall", (.78, .8, .86)))
bpy.ops.mesh.primitive_cube_add(size=1, location=(6, 12, 1.8)); st = bpy.context.object; st.scale = (9, 1.4, 2.6)
st.data.materials.append(toon("stand", (.38, .45, .68)))

# ---------- light / camera / render ----------
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(55), math.radians(10), math.radians(-35))); sun = bpy.context.object
sun.data.energy = 4.0; sun.data.angle = math.radians(5); sun.data.color = (1.0, .78, .52)
sun.rotation_euler = (math.radians(62), math.radians(8), math.radians(-48))       # warm low key from camera-left
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(120), 0, math.radians(150))); rim = bpy.context.object
rim.data.energy = 2.4; rim.data.color = (.62, .74, 1.0)                           # cool back/rim
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.66, .72, .9, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.9; sc.world = w
bpy.ops.object.camera_add(location=(0, -10, 1.0), rotation=(math.radians(90), 0, 0)); cam = bpy.context.object
cam.data.lens = 55; sc.camera = cam
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 10; cam.data.dof.aperture_fstop = 3.2   # soft background
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.eevee.taa_render_samples = int(os.environ.get("SAMPLES", 48))
if hasattr(sc.eevee, "use_soft_shadows"): sc.eevee.use_soft_shadows = True
sc.render.resolution_x = int(os.environ.get("RES_X", 1920)); sc.render.resolution_y = int(os.environ.get("RES_Y", 1080))
sc.view_settings.view_transform = "Standard"
sc.render.film_transparent = False
sc.render.filepath = os.path.join(OUT, "lineup_3d_v2.png")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "lineup_3d_v2.blend"))
bpy.ops.render.render(write_still=True)

import numpy as np
def grade(path):
    img = bpy.data.images.load(path); w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(a); a = a.reshape(h, w, 4); rgb = a[..., :3].copy()
    y = np.linspace(1, 0, h)[:, None, None]                       # 1 = top
    hz = 0.52                                                     # horizon row (fraction from top)
    haze = np.exp(-((y * -1 + 1 - hz) / 0.12) ** 2) * 0.07       # warm haze at horizon
    rgb = rgb + haze * np.array([1.0, .82, .58], dtype=np.float32)
    lum = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)[:, None]
    rgb = lum + (rgb - lum) * 1.28                                # saturation
    rgb = np.clip(rgb, 0, 1); rgb = rgb + 0.35 * (rgb * rgb * (3 - 2 * rgb) - rgb)  # S-curve contrast
    rgb *= np.array([1.04, 1.0, .95], dtype=np.float32)           # warm grade
    br = np.clip(rgb - .78, 0, None)                              # bloom
    k = max(w // 90, 6)
    for ax in (0, 1):
        c = np.cumsum(np.pad(br, [(k, k) if i == ax else (0, 0) for i in range(3)], mode="edge"), axis=ax)
        br = (np.take(c, range(2 * k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * k), axis=ax)) / (2 * k)
    rgb = 1 - (1 - rgb) * (1 - br * 1.5)
    xx = np.linspace(-1, 1, w)[None, :, None]; yy = np.linspace(-1, 1, h)[:, None, None]
    rgb *= 1 - 0.28 * np.clip(xx ** 2 * .6 + yy ** 2 * .6, 0, 1)  # vignette
    rgb += (np.random.default_rng(1).standard_normal(rgb.shape).astype(np.float32)) * 0.008   # grain
    a[..., :3] = np.clip(rgb, 0, 1); a[..., 3] = 1
    o = bpy.data.images.new("graded", w, h); o.pixels.foreach_set(a.ravel()); o.filepath_raw = path.replace(".png", "_graded.png")
    o.file_format = "PNG"; o.save(); return o.filepath_raw
print("DONE", grade(sc.render.filepath))
