# v3: 4 stylised 3D characters (toon + ink lines) copied from the reference.
# Blender 4.2 LTS:  blender -b -P build_v3.py   env: PCT (resolution %), SAMPLES, ONLY (lineup|S|L|T|B, comma list)
import bpy, bmesh, os, math
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT_DIR", os.path.join(HERE, "out"))
PCT = int(os.environ.get("PCT", 100))
SAMPLES = int(os.environ.get("SAMPLES", 32))
ONLY = os.environ.get("ONLY", "lineup,S,L,T,B").split(",")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def newcol(n):
    c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
CH, ENV, TMP = newcol("chars"), newcol("env"), newcol("tmp")
TMP.hide_render = True
def activate(col):
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[col.name]

# ------------------------------------------------------------------ materials
LIGHT_NORM = 1.44   # max lit value (sun + sky) used to normalise toon bands
def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
TINT = {"skin": (0.84, 0.7, 0.68), "hair": (0.62, 0.55, 0.62), "cloth": (0.72, 0.74, 0.86),
        "leather": (0.6, 0.55, 0.6), "metal": (0.6, 0.6, 0.7), "plain": (1, 1, 1), "env": (0.7, 0.72, 0.85)}
_mats = {}
def toon(name, srgb, kind="cloth"):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); em = N("ShaderNodeEmission")
    df = N("ShaderNodeBsdfDiffuse"); s2 = N("ShaderNodeShaderToRGB"); tc = N("ShaderNodeTexCoord")
    bump_s = {"skin": .05, "hair": .35, "cloth": .18, "leather": .25, "metal": .0, "plain": 0, "env": .15}[kind]
    if bump_s:
        nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = {"hair": 30, "skin": 120}.get(kind, 45)
        nz.inputs["Detail"].default_value = 6; L(tc.outputs["Object"], nz.inputs["Vector"])
        h = nz.outputs["Fac"]
        if kind == "hair":   # strands
            wv = N("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 60; wv.inputs["Distortion"].default_value = 4
            wv.wave_type = "BANDS"; wv.bands_direction = "Z"; L(tc.outputs["Object"], wv.inputs["Vector"]); h = wv.outputs["Fac"]
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_s; bp.inputs["Distance"].default_value = .01
        L(h, bp.inputs["Height"]); L(bp.outputs["Normal"], df.inputs["Normal"])
    df.inputs["Color"].default_value = (1, 1, 1, 1)
    L(df.outputs[0], s2.inputs[0])
    bw = N("ShaderNodeRGBToBW"); L(s2.outputs[0], bw.inputs[0])
    nv = N("ShaderNodeMath"); nv.operation = "DIVIDE"; nv.inputs[1].default_value = LIGHT_NORM; L(bw.outputs[0], nv.inputs[0])
    def ramp(a, b):
        r = N("ShaderNodeValToRGB"); r.color_ramp.interpolation = "LINEAR"
        e = r.color_ramp.elements; e[0].position = a; e[0].color = (0, 0, 0, 1); e[1].position = b; e[1].color = (1, 1, 1, 1)
        L(nv.outputs[0], r.inputs[0]); return r.outputs[0]
    def col(c): return (*[lin(x) for x in c], 1)
    def mix(fac, a, b):
        x = N("ShaderNodeMix"); x.data_type = "RGBA"
        for i, v in ((6, a), (7, b)):
            if isinstance(v, tuple): x.inputs[i].default_value = v
            else: L(v, x.inputs[i])
        if isinstance(fac, float): x.inputs[0].default_value = fac
        else: L(fac, x.inputs[0])
        return x.outputs[2]
    t = TINT[kind]
    shadow = tuple(max(0, min(1, srgb[i] * t[i])) for i in range(3))
    light = tuple(min(1, c * 1.06 + .035) for c in srgb)
    vr = N("ShaderNodeTexNoise"); vr.inputs["Scale"].default_value = 4; L(tc.outputs["Object"], vr.inputs["Vector"])
    vm = N("ShaderNodeMapRange"); vm.inputs[3].default_value = .0; vm.inputs[4].default_value = .35; L(vr.outputs["Fac"], vm.inputs[0])
    base = mix(vm.outputs[0], col(srgb), col(tuple(c * .9 for c in srgb)))   # painterly colour variation
    if kind == "plain":
        c = base
    else:
        c = mix(ramp(.37, .42), col(shadow), base)
        c = mix(ramp(.93, .97), c, col(light))
    L(c, em.inputs[0]); L(em.outputs[0], out.inputs[0]); _mats[name] = m
    return m

# ------------------------------------------------------------------ metaball builder
SURF = 0.575   # surface radius of an isolated element of radius 1 (stiffness 2, threshold .6)
class Meta:
    def __init__(s, name, cx, res=0.009):
        s.name, s.cx, s.res, s.els = name, cx, res, []
    def _p(s, p): return Vector((s.cx + p[0], p[1], p[2]))
    def ball(s, p, r, core=True): s.els.append(("BALL", s._p(p), r / SURF, None, None, core))
    def ell(s, p, ax, rot=(0, 0, 0), core=True):
        s.els.append(("ELLIPSOID", s._p(p), 1 / SURF, ax, Euler(rot).to_quaternion(), core))
    def cap(s, a, b, r, core=True):
        a, b = s._p(a), s._p(b); d = b - a
        s.els.append(("CAPSULE", (a + b) / 2, r / SURF, (d.length / 2, 1, 1), Vector((1, 0, 0)).rotation_difference(d.normalized()), core))
    def cube(s, p, half, rnd, rot=(0, 0, 0), core=True):
        s.els.append(("CUBE", s._p(p), rnd / SURF, tuple(h - rnd for h in half), Euler(rot).to_quaternion(), core))
    def _build(s, name, els, col):
        mb = bpy.data.metaballs.new(name); mb.resolution = mb.render_resolution = s.res; mb.threshold = .6
        o = bpy.data.objects.new(name, mb); col.objects.link(o)
        for t, co, r, size, q, _ in els:
            e = mb.elements.new(); e.type = t; e.co = co; e.radius = r
            if size: e.size_x, e.size_y, e.size_z = size
            if q: e.rotation = q
        bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.convert(target="MESH"); return bpy.context.object
    def done(s, mat, want_core=False):
        o = s._build(s.name, s.els, CH); o.data.materials.append(mat); smooth(o)
        if want_core:
            s.core = s._build(s.name + "core", [e for e in s.els if e[5]], TMP)
        return o

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def apply_mod(o, m):
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=m.name)

# convex helper solids, described as planes (point, outward normal) -- used to keep / cut garment regions
def kbox(cx, c, half, rot=(0, 0, 0)):
    R = Euler(rot).to_matrix(); C = Vector((cx + c[0], c[1], c[2])); P = []
    for i in range(3):
        ax = Vector(R.col[i])
        for sg in (1, -1): P.append((C + ax * sg * half[i], ax * sg))
    return P
def kcyl(cx, c, r, sz=1.0, seg=28):
    """infinite elliptic prism along Y (front-back); radius r in x, r*sz in z"""
    C = Vector((cx + c[0], c[1], c[2])); P = []
    for k in range(seg):
        t = 2 * math.pi * k / seg
        P.append((C + Vector((r * math.cos(t), 0, r * sz * math.sin(t))), Vector((math.cos(t) / r, 0, math.sin(t) / (r * sz))).normalized()))
    return P
def inside(p, planes, m=0.0): return all((p - pc).dot(n) <= m for pc, n in planes)

def _region(bm, keep, cuts):
    for planes in ([keep] if keep else []) + list(cuts):
        for pc, n in planes:
            g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=pc, plane_no=n)
    dead = [f for f in bm.faces if (keep and not inside(f.calc_center_median(), keep, 1e-5))
            or any(inside(f.calc_center_median(), c, -1e-5) for c in cuts)]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])

def _rim(o, t=.004):
    so = o.modifiers.new("rim", "SOLIDIFY"); so.thickness = t; so.offset = -1

def shell(src, off, mat, keep=None, cuts=(), name="cloth", folds=0.0):
    """garment = source surface pushed out along normals, kept inside `keep`, minus `cuts` (clean planar edges)"""
    me = src.data.copy(); me.materials.clear(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); CH.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me)
    if keep:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not inside(v.co, keep, .04)], context="VERTS")
    bm.normal_update()
    for v in bm.verts: v.co += v.normal * off
    for _ in range(3): bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    _region(bm, keep, cuts); bm.to_mesh(me); bm.free()
    if folds:
        tx = bpy.data.textures.get("folds") or bpy.data.textures.new("folds", "CLOUDS"); tx.noise_scale = .12
        d = o.modifiers.new("f", "DISPLACE"); d.texture = tx; d.strength = folds; d.texture_coords = "GLOBAL"
    _rim(o); smooth(o); return o

def cut_mesh(o, cuts):
    bm = bmesh.new(); bm.from_mesh(o.data); _region(bm, None, cuts); bm.to_mesh(o.data); bm.free()
    _rim(o); smooth(o); return o

def sphere(cx, p, ax, mat):
    activate(CH); bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(cx + p[0], p[1], p[2]))
    o = bpy.context.object; o.scale = ax; o.data.materials.append(mat); smooth(o); return o

WHITE_EYE = ("eyewhite", (0.97, 0.96, 0.94), "plain")
DARK = ("pupil", (0.08, 0.05, 0.05), "plain")
def eyes(cx, x, y, z, w, h, iris=None, pupil=.0065, irisr=None):
    for s in (-1, 1):
        sphere(cx, (s * x, y, z), (w, .007, h), toon(*WHITE_EYE))
        if iris:
            sphere(cx, (s * x, y - .006, z), (irisr, .004, irisr * 1.1), toon("iris" + str(iris), iris, "plain"))
            sphere(cx, (s * x, y - .0095, z), (pupil * .6, .002, pupil * .7), toon(*DARK))
        else:
            sphere(cx, (s * x, y - .006, z), (pupil, .003, pupil * 1.1), toon(*DARK))

# ------------------------------------------------------------------ characters
def strongman(cx):
    SK = toon("S_skin", (0.93, 0.72, 0.58), "skin"); BL = toon("S_blue", (0.13, 0.3, 0.78))
    WH = toon("white", (0.93, 0.93, 0.95)); GD = toon("gold", (0.93, 0.72, 0.18), "metal")
    legs = {-1: ((-.11, 0, .92), (-.125, -.06, .52), (-.13, -.05, .1)), 1: ((.11, 0, .92), (.125, .02, .52), (.13, .07, .13))}
    m = Meta("S_skin", cx)
    m.ell((0, .01, .97), (.2, .14, .12)); m.ell((0, -.01, 1.11), (.2, .14, .13)); m.ell((0, 0, 1.28), (.25, .16, .15))
    m.ell((0, 0, 1.44), (.29, .16, .12))
    for s in (-1, 1):
        m.ell((s * .1, .05, .93), (.11, .09, .1))
        m.ell((s * .2, .03, 1.3), (.09, .1, .17), (0, s * .15, 0))
        m.ell((s * .115, -.075, 1.41), (.12, .07, .085))
        m.cap((s * .05, .02, 1.68), (s * .25, .02, 1.57), .075)
        m.ell((s * .31, 0, 1.52), (.105, .11, .115))
        m.cap((s * .33, 0, 1.5), (s * .39, -.01, 1.23), .07, core=False)
        m.ell((s * .37, -.06, 1.36), (.075, .075, .12), core=False); m.ell((s * .39, .04, 1.37), (.075, .075, .13), core=False)
        m.ball((s * .395, 0, 1.21), .06, core=False)
        m.cap((s * .395, 0, 1.2), (s * .42, -.03, .96), .062, core=False); m.ell((s * .41, -.02, 1.12), (.07, .07, .1), core=False)
        hip, knee, ank = legs[s]
        m.cap(hip, knee, .095); m.ell((s * .12, knee[1] / 2 - .04, .73), (.1, .1, .17)); m.ell((s * .17, knee[1] / 2, .75), (.06, .08, .15))
        m.ball(knee, .065); m.ell((knee[0], knee[1] - .055, .53), (.04, .03, .04))
        m.cap(knee, ank, .052); m.ell((s * .13, (knee[1] + ank[1]) / 2 + .03, .37), (.065, .065, .11))
    m.cap((0, 0, 1.56), (0, 0, 1.72), .085)
    m.ell((0, 0, 1.82), (.1, .11, .105)); m.ell((0, -.035, 1.725), (.092, .085, .07)); m.ell((0, -.07, 1.69), (.05, .04, .03))
    for s in (-1, 1):
        m.ell((s * .055, -.08, 1.765), (.04, .03, .03)); m.ell((s * .105, 0, 1.785), (.022, .035, .045))
        m.ball((s * .02, -.115, 1.758), .016)
    m.cap((0, -.1, 1.815), (0, -.128, 1.765), .018); m.ball((0, -.13, 1.762), .024)
    m.cap((-.06, -.098, 1.83), (.06, -.098, 1.83), .018)
    body = m.done(SK, want_core=True); core = m.core

    h = Meta("S_hair", cx); h.cube((0, .005, 1.925), (.107, .108, .048), .025)
    h.ell((0, .06, 1.84), (.09, .06, .07))
    for s in (-1, 1): h.ell((s * .095, 0, 1.845), (.02, .085, .06))
    h.done(toon("S_hair", (0.74, 0.28, 0.13), "hair"))
    b = Meta("S_beard", cx); b.ell((0, -.055, 1.715), (.098, .075, .06)); b.ell((0, -.085, 1.685), (.06, .045, .04))
    for s in (-1, 1):
        b.cap((s * .098, -.01, 1.8), (s * .08, -.06, 1.73), .022); b.cap((s * .045, -.125, 1.748), (0, -.132, 1.755), .013)
    b.done(toon("S_beard", (0.6, 0.22, 0.12), "hair"))
    mo = Meta("S_mouth", cx, .004); mo.cap((-.03, -.134, 1.735), (0, -.139, 1.728), .005); mo.cap((0, -.139, 1.728), (.03, -.134, 1.735), .005)
    mo.done(toon(*DARK))
    eyes(cx, .04, -.108, 1.797, .016, .011)
    br = Meta("S_brow", cx, .005)
    for s in (-1, 1): br.cap((s * .068, -.103, 1.822), (s * .02, -.112, 1.815), .009)
    br.done(toon("S_beard", (0.6, 0.22, 0.12), "hair"))

    # singlet: deep scoop + big armholes, follows the muscles
    shell(core, .012, BL, keep=kbox(cx, (0, 0, 1.33), (.3, .25, .33)),
          cuts=[kcyl(cx, (0, 0, 1.6), .13, sz=1.3)] + [kcyl(cx, (s * .33, 0, 1.42), .14, sz=1.6) for s in (-1, 1)], name="S_singlet")
    shell(core, .03, toon("S_belt", (0.38, 0.22, 0.13), "leather"), keep=kbox(cx, (0, 0, 1.045), (.3, .25, .05)), name="S_belt")
    activate(CH); bpy.ops.mesh.primitive_torus_add(major_radius=.034, minor_radius=.008, location=(cx, -.19, 1.045), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(toon("silver", (0.85, 0.84, 0.8), "metal")); smooth(bpy.context.object)
    shorts = shell(core, .03, BL, keep=kbox(cx, (0, 0, .83), (.3, .3, .225)), folds=.006, name="S_shorts")
    for s in (-1, 1):
        hip, knee, _ = legs[s]
        shell(shorts, .005, WH, keep=kbox(cx, (knee[0], (hip[1] + knee[1]) * .45, .615), (.17, .2, .016)), name="S_piping")
        shell(shorts, .004, WH, keep=kbox(cx, (s * .25, 0, .8), (.02, .25, .2)), name="S_stripe")
        shell(body, .012, GD, keep=kbox(cx, (s * .418, -.028, .98), (.11, .11, .022)), name="S_wrist")
        _, _, ank = legs[s]
        shell(body, .012, WH, keep=kbox(cx, (ank[0], ank[1], ank[2] + .07), (.09, .09, .06)), name="S_sock")
    g = Meta("S_glove", cx)
    for s in (-1, 1):
        g.ball((s * .425, -.03, .93), .046); g.ell((s * .43, -.035, .865), (.055, .05, .07))
        g.cap((s * .405, -.075, .84), (s * .455, -.07, .845), .03); g.ell((s * .405, -.07, .885), (.02, .02, .035))
    g.done(WH)
    shoes(cx, "S", legs, WH, toon("S_blue", (0.13, 0.3, 0.78)), size=1.1)

def shoes(cx, tag, legs, mat, accent=None, size=1.0, kind="sneaker"):
    z = Meta(tag + "_shoe", cx)
    for s, (_, _, a) in legs.items():
        x, y, h = a[0], a[1], max(0, a[2] - .1)
        z.cube((x, y - .05 * size, .025 + h), (.055 * size, .13 * size, .025), .02)
        z.ell((x, y - .04 * size, .07 + h), (.055 * size, .115 * size, .05))
        z.ell((x, y + .04, .075 + h), (.05 * size, .05, .055)); z.ell((x, y - .13 * size, .045 + h), (.048 * size, .05, .035))
    o = z.done(mat)
    if accent:
        for s, (_, _, a) in legs.items():
            shell(o, .003, accent, keep=kbox(cx, (a[0] + s * .05, a[1] - .02, .07 + max(0, a[2] - .1)), (.02, .06, .025)), name=tag + "_acc")
    return o

def longarm(cx):
    SK = toon("L_skin", (0.36, 0.22, 0.14), "skin"); WH = toon("L_top", (0.9, 0.9, 0.88)); GR = toon("L_green", (0.14, 0.4, 0.25))
    legs = {-1: ((-.085, 0, .93), (-.09, -.04, .52), (-.09, -.03, .1)), 1: ((.085, 0, .93), (.09, .01, .52), (.09, .05, .11))}
    m = Meta("L_skin", cx)
    m.ell((0, .01, .97), (.15, .1, .1)); m.ell((0, 0, 1.12), (.13, .09, .13)); m.ell((0, 0, 1.3), (.16, .1, .15))
    m.ell((0, -.01, 1.42), (.18, .1, .11))
    for s in (-1, 1): m.ell((s * .08, -.06, 1.42), (.08, .05, .06))
    # viewer-left: huge lumpy shoulder & arm
    m.cap((-.04, .02, 1.66), (-.2, .02, 1.56), .065); m.ell((-.25, 0, 1.5), (.13, .12, .13))
    m.cap((-.27, 0, 1.48), (-.29, 0, 1.2), .085, core=False); m.ell((-.27, -.04, 1.33), (.09, .09, .13), core=False)
    m.ball((-.29, 0, 1.18), .062, core=False)
    m.cap((-.29, 0, 1.18), (-.275, -.03, .8), .06, core=False); m.ell((-.285, -.02, 1.07), (.065, .06, .1), core=False)
    # viewer-right
    m.cap((.04, .02, 1.66), (.17, .02, 1.58), .045); m.ell((.21, 0, 1.52), (.08, .09, .09))
    m.cap((.22, 0, 1.5), (.26, 0, 1.17), .062, core=False); m.ball((.26, 0, 1.16), .05, core=False)
    m.cap((.26, 0, 1.16), (.27, -.03, .8), .05, core=False)
    for s, x in ((-1, -.275), (1, .27)):
        m.ell((x, -.035, .74), (.03, .05, .07), core=False)
        for i, dy in enumerate((-.07, -.05, -.03, -.012)):
            m.cap((x, dy, .7), (x + s * .004, dy + .005, .62 + i * .008), .013, core=False)
        m.cap((x - s * .015, -.08, .75), (x - s * .02, -.09, .69), .014, core=False)
    for s in (-1, 1):
        hip, knee, ank = legs[s]
        m.cap(hip, knee, .07); m.ell((s * .09, knee[1] / 2 - .02, .74), (.07, .07, .15)); m.ball(knee, .048)
        m.cap(knee, ank, .045); m.ell((s * .09, (knee[1] + ank[1]) / 2 + .025, .38), (.05, .05, .1))
    m.cap((0, .01, 1.56), (0, .01, 1.76), .045)
    m.ell((0, .005, 1.87), (.085, .095, .1)); m.ell((0, -.025, 1.79), (.07, .075, .06)); m.ball((0, -.07, 1.755), .03)
    for s in (-1, 1):
        m.ell((s * .05, -.07, 1.83), (.03, .025, .025)); m.ell((s * .088, .005, 1.84), (.016, .03, .035)); m.ball((s * .018, -.095, 1.815), .014)
    m.cap((0, -.088, 1.86), (0, -.103, 1.82), .014); m.ball((0, -.104, 1.818), .02)
    m.cap((-.045, -.088, 1.875), (.045, -.088, 1.875), .013)
    body = m.done(SK, want_core=True); core = m.core
    eyes(cx, .033, -.09, 1.85, .014, .008)
    br = Meta("L_brow", cx, .005)
    for s in (-1, 1): br.cap((s * .05, -.087, 1.873), (s * .015, -.093, 1.871), .0055)
    br.done(toon("L_brow", (0.12, 0.07, 0.05), "hair"))
    lp = Meta("L_lip", cx, .004); lp.cap((-.022, -.094, 1.79), (.022, -.094, 1.79), .007); lp.done(toon("L_lip", (0.28, 0.15, 0.11), "skin"))
    # one-shoulder top: diagonal neckline from right shoulder to left armpit
    a = math.atan2(.24, .29); nrm = Vector((-math.sin(a), 0, math.cos(a))); mid = Vector((-.025, 0, 1.5))
    top = shell(core, .018, WH, keep=kbox(cx, (0, 0, 1.3), (.24, .25, .37)),
                cuts=[kbox(cx, tuple(mid + nrm * .3), (.6, .4, .3), (0, -a, 0)), kcyl(cx, (.28, 0, 1.42), .1, sz=1.5)], name="L_top")
    shell(top, .004, toon("L_trim", (0.2, 0.5, 0.32)), keep=kbox(cx, tuple(mid - nrm * .012), (.4, .3, .016), (0, -a, 0)), name="L_trim")
    pants = shell(core, .012, GR, keep=kbox(cx, (0, 0, .6), (.2, .25, .4)), folds=.006, name="L_pants")
    shell(pants, .003, toon("L_stripe", (0.72, 0.82, 0.74)), keep=kbox(cx, (-.15, -.03, .6), (.02, .06, .36)), name="L_stripe")
    bo = Meta("L_boot", cx)
    for s in (-1, 1):
        _, _, a_ = legs[s]; x, y = a_[0], a_[1]
        bo.cap((x, y, .25), (x, y, .08), .058); bo.ell((x, y - .06, .055), (.055, .12, .05)); bo.cube((x, y - .05, .02), (.06, .13, .02), .015)
    bo.done(WH)

def thin(cx):
    SK = toon("T_skin", (0.9, 0.82, 0.74), "skin"); TE = toon("T_teal", (0.47, 0.77, 0.69)); DK = toon("T_pants", (0.2, 0.21, 0.27))
    HA = toon("T_hair", (0.07, 0.07, 0.09), "hair")
    legs = {-1: ((-.07, 0, .98), (-.075, -.12, .56), (-.08, -.02, .1)), 1: ((.07, 0, .98), (.08, .02, .53), (.085, .04, .09))}
    m = Meta("T_skin", cx, .008)
    m.ell((0, .01, 1.0), (.13, .09, .1)); m.ell((0, 0, 1.17), (.115, .08, .13)); m.ell((0, 0, 1.35), (.13, .085, .14))
    m.ell((0, 0, 1.48), (.145, .085, .1))
    for s in (-1, 1):
        m.cap((s * .04, .01, 1.7), (s * .17, .01, 1.6), .04); m.ell((s * .18, 0, 1.57), (.05, .055, .06))
    # viewer-left arm hangs, viewer-right hand crosses to the crotch
    m.cap((-.19, 0, 1.56), (-.21, 0, 1.22), .036, core=False); m.ball((-.21, 0, 1.22), .033, core=False)
    m.cap((-.21, 0, 1.22), (-.2, -.03, .95), .03, core=False); m.ell((-.198, -.04, .88), (.022, .04, .055), core=False)
    for i, dy in enumerate((-.065, -.048, -.032, -.018)):
        m.cap((-.198, dy, .84), (-.195, dy + .004, .77 + i * .006), .0105, core=False)
    m.cap((.19, 0, 1.56), (.2, -.03, 1.22), .036, core=False); m.ball((.2, -.03, 1.22), .033, core=False)
    m.cap((.2, -.03, 1.22), (.07, -.12, .97), .03, core=False); m.ell((.045, -.13, .92), (.045, .02, .04), (0, .5, 0), core=False)
    for i in range(4):
        m.cap((.03 - i * .004, -.135, .89 - i * .012), (-.015 - i * .004, -.14, .85 - i * .012), .0105, core=False)
    m.cap((.06, -.115, .93), (.03, -.135, .95), .011, core=False)
    for s in (-1, 1):
        hip, knee, ank = legs[s]
        m.cap(hip, knee, .048); m.ball(knee, .04); m.cap(knee, ank, .036); m.ell((knee[0], (knee[1] + ank[1]) / 2 + .02, .38), (.04, .04, .09))
        m.cap(ank, (ank[0], ank[1] - .13, .03), .03)
    m.cap((0, .01, 1.6), (0, .02, 1.8), .03)
    m.ell((0, .01, 1.9), (.075, .085, .09)); m.ell((0, -.02, 1.83), (.06, .07, .07)); m.ball((0, -.055, 1.78), .022)
    for s in (-1, 1): m.ell((s * .074, .01, 1.86), (.013, .022, .03)); m.ball((s * .014, -.082, 1.848), .011)
    m.cap((0, -.078, 1.89), (0, -.09, 1.85), .011); m.ball((0, -.091, 1.848), .014)
    body = m.done(SK, want_core=True); core = m.core
    lid = Meta("T_lid", cx, .003)
    for s in (-1, 1):
        lid.cap((s * .046, -.079, 1.876), (s * .014, -.088, 1.871), .0045)
        lid.cap((s * .046, -.078, 1.896), (s * .016, -.087, 1.893), .0048)
    lid.cap((-.016, -.074, 1.81), (.016, -.074, 1.808), .0035)
    lid.done(toon(*DARK))
    for s in (-1, 1): sphere(cx, (s * .03, -.086, 1.868), (.0065, .003, .0045), toon(*DARK))
    h = Meta("T_hair", cx, .006)
    h.ell((0, .02, 1.925), (.083, .093, .075)); h.ell((0, .06, 1.87), (.075, .05, .08))
    for s in (-1, 1):
        h.ell((s * .05, -.01, 1.93), (.045, .08, .06)); h.cap((s * .077, -.02, 1.92), (s * .082, -.04, 1.78), .021)
    h.cap((-.045, -.076, 1.93), (-.058, -.079, 1.8), .014)
    h.cap((.0, .1, 1.86), (.03, .14, 1.62), .03); h.cap((.03, .14, 1.62), (.04, .12, 1.48), .022)
    h.done(HA)
    tank = shell(core, .014, TE, keep=kbox(cx, (0, 0, 1.33), (.17, .2, .34)),
                 cuts=[kcyl(cx, (0, 0, 1.68), .09, sz=1.3)] + [kcyl(cx, (s * .2, 0, 1.48), .07, sz=1.8) for s in (-1, 1)], folds=.004, name="T_tank")
    TR = toon("T_trim", (0.93, 0.95, 0.94))
    shell(tank, .003, TR, keep=kcyl(cx, (0, 0, 1.68), .105, sz=1.3), name="T_trim")
    for s in (-1, 1): shell(tank, .003, TR, keep=kcyl(cx, (s * .2, 0, 1.48), .085, sz=1.8), name="T_trim")
    shell(core, .034, DK, keep=kbox(cx, (0, 0, .69), (.2, .3, .33)), folds=.014, name="T_pants")
    sl = Meta("T_slip", cx)
    for s in (-1, 1):
        _, _, a_ = legs[s]; x, y = a_[0], a_[1]
        sl.cube((x, y - .07, .012), (.045, .12, .012), .01); sl.ell((x, y - .085, .04), (.046, .04, .018))
    sl.done(toon("T_slip", (0.17, 0.2, 0.32)))

def blonde(cx):
    SK = toon("B_skin", (0.96, 0.85, 0.77), "skin"); WH = toon("B_white", (0.93, 0.93, 0.95)); RD = toon("B_red", (0.84, 0.13, 0.15))
    BK = toon("B_black", (0.09, 0.09, 0.12)); HA = toon("B_hair", (0.93, 0.85, 0.58), "hair")
    legs = {-1: ((-.08, 0, .92), (-.08, -.1, .52), (-.075, -.1, .1)), 1: ((.08, 0, .92), (.085, .06, .5), (.095, .16, .14))}
    arms = {-1: ((-.2, 0, 1.5), (-.23, -.06, 1.22), (-.22, -.12, 1.0)), 1: ((.2, 0, 1.5), (.24, .04, 1.22), (.25, 0, .98))}
    m = Meta("B_skin", cx, .008)
    m.ell((0, .01, .96), (.14, .095, .1)); m.ell((0, 0, 1.12), (.125, .085, .13)); m.ell((0, 0, 1.3), (.15, .095, .14))
    m.ell((0, 0, 1.41), (.165, .095, .1))
    for s in (-1, 1):
        sh_, el, wr = arms[s]
        m.cap((s * .04, .01, 1.6), (s * .17, .01, 1.52), .045); m.ell((s * .19, 0, 1.49), (.065, .07, .075))
        m.cap(sh_, el, .046, core=False); m.ball(el, .04, core=False); m.cap(el, wr, .038, core=False)
        hand = (wr[0], wr[1] - .02, wr[2] - .07)
        m.ell(hand, (.03, .04, .045), core=False); m.cap((hand[0], hand[1] - .03, hand[2] - .02), (hand[0], hand[1] + .02, hand[2] - .03), .02, core=False)
        hip, knee, ank = legs[s]
        m.cap(hip, knee, .062); m.ell((s * .085, knee[1] / 2 - .02, .72), (.065, .065, .14)); m.ball(knee, .045)
        m.cap(knee, ank, .042); m.ell((ank[0], (knee[1] + ank[1]) / 2 + .03, .35), (.048, .048, .1))
    m.cap((0, .01, 1.52), (0, .01, 1.68), .036)
    m.ell((0, 0, 1.8), (.08, .09, .09)); m.ell((0, -.03, 1.73), (.065, .07, .06)); m.ball((0, -.068, 1.69), .025)
    for s in (-1, 1):
        m.ell((s * .045, -.07, 1.755), (.028, .02, .022)); m.ell((s * .082, 0, 1.77), (.014, .025, .032)); m.ball((s * .016, -.088, 1.738), .012)
    m.cap((0, -.083, 1.785), (0, -.097, 1.745), .012); m.ball((0, -.097, 1.742), .016)
    body = m.done(SK, want_core=True); core = m.core
    eyes(cx, .032, -.087, 1.777, .017, .012, iris=(0.55, 0.42, 0.85), irisr=.0085)
    br = Meta("B_brow", cx, .004)
    for s in (-1, 1): br.cap((s * .055, -.077, 1.8), (s * .016, -.087, 1.799), .0055)
    br.cap((-.022, -.088, 1.716), (.024, -.083, 1.723), .0035)
    br.done(toon("B_brow", (0.45, 0.34, 0.2), "hair"))
    h = Meta("B_hair", cx, .006)
    h.ell((0, .02, 1.83), (.085, .09, .07)); h.ell((0, 0, 1.9), (.07, .08, .05)); h.ell((0, .07, 1.8), (.07, .04, .07))
    h.cap((-.03, -.075, 1.86), (-.005, -.04, 1.935), .036); h.cap((.03, -.07, 1.86), (.035, -.03, 1.925), .032); h.cap((0, -.03, 1.93), (.01, .06, 1.9), .04)
    for s in (-1, 1): h.ell((s * .08, 0, 1.81), (.015, .07, .05))
    h.done(HA)
    jacket = shell(body, .016, WH, keep=kbox(cx, (0, 0, 1.31), (.4, .3, .29)), cuts=[kcyl(cx, (0, -.05, 1.63), .06, sz=2.2)], folds=.004, name="B_jacket")
    shell(jacket, .005, RD, keep=kbox(cx, (0, 0, 1.56), (.4, .3, .12)), name="B_yoke")
    shell(jacket, .006, WH, keep=kbox(cx, (0, 0, 1.045), (.19, .2, .026)), name="B_hem")
    for s in (-1, 1):
        _, el, wr = arms[s]; c = Vector(wr) + (Vector(el) - Vector(wr)).normalized() * .04
        shell(body, .022, RD, keep=kbox(cx, tuple(c), (.06, .06, .026)), name="B_cuff")
    zp = Meta("B_zip", cx, .004); zp.cap((0, -.118, 1.05), (0, -.122, 1.52), .005); zp.done(toon("zip", (0.45, 0.45, 0.5), "metal"))
    pants = shell(core, .012, BK, keep=kbox(cx, (0, 0, .56), (.2, .3, .45)), folds=.003, name="B_pants")
    st = Meta("B_stripe", cx, .004)
    for s in (-1, 1):
        hip, knee, ank = legs[s]
        pts = [(hip[0] + s * .072, hip[1], hip[2]), (knee[0] + s * .057, knee[1], knee[2]), (ank[0] + s * .052, ank[1], ank[2] + .04)]
        st.cap(pts[0], pts[1], .006); st.cap(pts[1], pts[2], .006)
    st.done(WH)
    shoes(cx, "B", legs, toon("B_gold", (0.88, 0.68, 0.18), "metal"), size=.95)

# ------------------------------------------------------------------ environment
def env():
    activate(ENV)
    def flat(name, loc, scale, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object
        o.scale = scale; o.data.materials.append(mat); return o
    # grass with mown stripes (one material, no rim tricks)
    g = bpy.data.materials.new("grass"); g.use_nodes = True; nt = g.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); em = N("ShaderNodeEmission"); tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sp.inputs[0]); mt = N("ShaderNodeMath"); mt.operation = "SINE"
    mm = N("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 1.4; L(sp.outputs[0], mm.inputs[0]); L(mm.outputs[0], mt.inputs[0])
    gt = N("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0; L(mt.outputs[0], gt.inputs[0])
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; L(tc.outputs["Object"], nz.inputs["Vector"])
    a = N("ShaderNodeMix"); a.data_type = "RGBA"; a.inputs[6].default_value = (*[lin(c) for c in (0.33, 0.56, 0.22)], 1)
    a.inputs[7].default_value = (*[lin(c) for c in (0.39, 0.64, 0.27)], 1); L(gt.outputs[0], a.inputs[0])
    b = N("ShaderNodeMix"); b.data_type = "RGBA"; b.blend_type = "MULTIPLY"; b.inputs[0].default_value = .25
    L(a.outputs[2], b.inputs[6]); L(nz.outputs["Color"], b.inputs[7])
    df = N("ShaderNodeBsdfDiffuse"); s2 = N("ShaderNodeShaderToRGB"); L(df.outputs[0], s2.inputs[0])
    rr = N("ShaderNodeMapRange"); rr.inputs[3].default_value = .62; rr.inputs[4].default_value = 1.0; L(s2.outputs[0], rr.inputs[0])
    c = N("ShaderNodeMix"); c.data_type = "RGBA"; c.blend_type = "MULTIPLY"; c.inputs[0].default_value = 1
    L(b.outputs[2], c.inputs[6]); L(rr.outputs[0], c.inputs[7]); L(c.outputs[2], em.inputs[0]); L(em.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 10, 0)); gp = bpy.context.object; gp.scale = (90, 60, 1); gp.data.materials.append(g)
    lm = toon("fieldline", (0.95, 0.95, 0.93), "plain")
    flat("line", (0, 3.0, .003), (90, .1, .004), lm); flat("line2", (0, -1.2, .003), (90, .08, .004), lm)
    # sky: grey clouds top, warm yellow band at the horizon
    sky = bpy.data.materials.new("sky"); sky.use_nodes = True; nt = sky.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); em = N("ShaderNodeEmission"); tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sp.inputs[0])
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4; nz.inputs["Detail"].default_value = 4
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 3.5, 1); L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], nz.inputs["Vector"])
    ad = N("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .22; L(nz.outputs["Fac"], ad.inputs[0]); L(sp.outputs[1], ad.inputs[2])
    r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements
    for i, (p, cc) in enumerate(((0.2, (0.98, 0.9, 0.62)), (0.34, (0.94, 0.86, 0.66)), (0.46, (0.72, 0.74, 0.78)), (0.7, (0.6, 0.64, 0.72)))):
        el = e[i] if i < 2 else e.new(p); el.position = p; el.color = (*[lin(x) for x in cc], 1)
    L(ad.outputs[0], r.inputs[0]); L(r.outputs[0], em.inputs[0]); L(em.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 40, 10), rotation=(math.pi / 2, 0, 0)); sp_ = bpy.context.object
    sp_.scale = (160, 40, 1); sp_.data.materials.append(sky)
    E = lambda n, c: toon(n, c, "env")
    flat("wall", (0, 22, 1.3), (80, .4, 2.6), E("wall", (0.84, 0.84, 0.86)))
    flat("wallcap", (0, 21.7, 2.62), (80, .5, .12), E("wallcap", (0.3, 0.36, 0.6)))
    for i in range(7):   # stands, left
        flat("stand", (-16, 24 + i * .9, .9 + i * .55), (20, 1.0, .5), E("stand" + str(i % 2), (0.36, 0.42, 0.68) if i % 2 else (0.5, 0.56, 0.78)))
    flat("roof", (-16, 27, 6.2), (21, 6, .3), E("roof", (0.62, 0.64, 0.72)))
    flat("build", (17, 30, 4), (22, 8, 8), E("build", (0.42, 0.46, 0.6)))
    flat("build2", (17, 25.9, 3), (22, .2, 6), E("build2", (0.5, 0.54, 0.68)))
    flat("score", (6.5, 21, 3.8), (2.6, .3, 1.6), E("score", (0.25, 0.28, 0.35)))
    PO = E("post", (0.95, 0.95, 0.97))
    for x0, y0 in ((-6.0, 15), (9.5, 17)):
        for dx in (-1.4, 1.4):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.07, depth=7, location=(x0 + dx, y0, 3.5)); bpy.context.object.data.materials.append(PO)
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.12, depth=1.4, location=(x0 + dx, y0, .7)); bpy.context.object.data.materials.append(E("pad", (0.25, 0.32, 0.62)))
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.06, depth=2.8, location=(x0, y0, 3.0), rotation=(0, math.pi / 2, 0)); bpy.context.object.data.materials.append(PO)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.06, depth=9, location=(3.5, 20, 4.5)); bpy.context.object.data.materials.append(PO)
    flat("flag", (4.3, 20, 8.3), (1.5, .03, .9), E("flag", (0.78, 0.8, 0.86)))
    flat("bench", (11, 18, .45), (3, .6, .12), E("bench", (0.3, 0.33, 0.42))); flat("bench2", (-10, 17, .45), (3, .6, .12), E("bench", (0.3, 0.33, 0.42)))
    activate(CH)

# ------------------------------------------------------------------ build
POS = {"T": -2.4, "S": -0.8, "L": 0.8, "B": 2.4}
BUILD = {"T": thin, "S": strongman, "L": longarm, "B": blonde}
for k, f in BUILD.items(): f(POS[k])
env()
for o in list(TMP.objects): bpy.data.objects.remove(o)  # cores

# light: soft warm key from front-left, cool sky fill
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(52), 0, math.radians(-66))); key = bpy.context.object
key.data.energy = 3.0; key.data.color = (1.0, 0.9, 0.76); key.data.angle = math.radians(6)
w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.62, 0.66, 0.8, 1); bg.inputs[1].default_value = 0.7; sc.world = w

# render settings
sc.render.engine = "BLENDER_EEVEE_NEXT"; sc.eevee.taa_render_samples = SAMPLES
sc.view_settings.view_transform = "Standard"; sc.render.resolution_percentage = PCT
sc.render.use_freestyle = True; sc.render.line_thickness_mode = "ABSOLUTE"
fs = sc.view_layers[0].freestyle_settings; fs.crease_angle = math.radians(128)
ls = fs.linesets[0]; ls.select_by_collection = True; ls.collection = CH
ls.select_silhouette = ls.select_border = True; ls.select_crease = False; ls.select_contour = True
ink = bpy.data.linestyles.new("ink"); ls.linestyle = ink; ink.color = (0.11, 0.07, 0.05)
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 0.5

import numpy as np
def grade(path):
    img = bpy.data.images.load(path); w_, h_ = img.size
    a = np.empty(w_ * h_ * 4, dtype=np.float32); img.pixels.foreach_get(a); a = a.reshape(h_, w_, 4); rgb = a[..., :3]
    lum = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)[:, None]
    rgb = np.clip(lum + (rgb - lum) * 1.12, 0, 1)
    rgb = rgb + .18 * (rgb * rgb * (3 - 2 * rgb) - rgb)
    rgb *= np.array([1.03, 1.0, .96], dtype=np.float32)
    xx = np.linspace(-1, 1, w_)[None, :, None]; yy = np.linspace(-1, 1, h_)[:, None, None]
    rgb *= 1 - .16 * np.clip((xx ** 2 + yy ** 2) * .5, 0, 1)
    a[..., :3] = np.clip(rgb, 0, 1); a[..., 3] = 1
    o = bpy.data.images.new("g", w_, h_); o.pixels.foreach_set(a.ravel()); o.filepath_raw = path; o.file_format = "PNG"; o.save()

def shot(name, loc, lens, rx, ry, focus, thick):
    cam.location = loc; cam.rotation_euler = (math.radians(90), 0, 0); cam.data.lens = lens
    cam.data.dof.focus_distance = focus; sc.render.resolution_x, sc.render.resolution_y = rx, ry
    ink.thickness = thick * PCT / 100
    p = os.path.join(OUT, name + ".png"); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); grade(p); print("DONE", p, flush=True)

if "lineup" in ONLY: shot("v3_lineup", (0, -9.2, 1.05), 55, 1920, 1080, 9.2, 2.0)
for k in "TSLB":
    if k in ONLY: shot("v3_" + {"T": "thin", "S": "strong", "L": "longarm", "B": "blonde"}[k], (POS[k], -3.5, 1.0), 50, 1080, 1620, 3.5, 2.6)
