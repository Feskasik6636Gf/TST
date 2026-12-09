"""Герой: мускулистый человек MPFB + скелет Mixamo + мимика + мультяшная заливка -> hero.blend и тестовые кадры."""
import bpy, bmesh, math, os, sys, importlib, json, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT, CFG = sys.argv[sys.argv.index("--") + 1:][:2]
with open(CFG, encoding="utf-8-sig") as fh:
    H = json.load(fh).get("hero", {})
MU = H.get("muscle", 1.0)


def pair(k, light, shade):
    """Цвет из scene.json: пара [свет, тень] или один цвет, тогда тень темнее и холоднее."""
    v = H.get(k, [light, shade])
    if isinstance(v, str):
        c = [int(v[i:i + 2], 16) for i in (1, 3, 5)]
        v = [v, "#%02X%02X%02X" % (int(c[0] * .52), int(c[1] * .50), int(c[2] * .62))]
    return v


SKIN, HAIR = pair("skin", "#F2B58C", "#A9583F"), pair("hair", "#4A2C35", "#1D1120")
SHIRT, SHORTS, SHOES = pair("shirt", "#35B5A2", "#176070"), pair("shorts", "#35426E", "#171C38"), pair("shoes", "#E8604C", "#8E3A34")
S = "bl_ext.blender_org.mpfb.services."
HumanService = importlib.import_module(S + "humanservice").HumanService
TargetService = importlib.import_module(S + "targetservice").TargetService
T = importlib.import_module(S + "locationservice").LocationService.get_mpfb_data("targets")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene

# ---------- тело ----------
h = HumanService.create_human(macro_detail_dict={"gender": 1.0, "age": .5, "muscle": .4 + .6 * MU, "weight": H.get("weight", .6), "proportions": .95, "height": .62,
                                                 "cupsize": .5, "firmness": .5, "race": {"asian": 0., "caucasian": 1., "african": 0.}})
h.name = "Hero"


def tgt(rel, w, name=None):
    TargetService.load_target(h, os.path.join(T, rel + ".target.gz"), weight=w * MU if "muscle" in rel else w, name=name)


for s in "lr":
    tgt(f"arms/{s}-upperarm-muscle-incr", 1.5); tgt(f"arms/{s}-upperarm-shoulder-muscle-incr", 1.4); tgt(f"arms/{s}-lowerarm-muscle-incr", 1.3)
    tgt(f"arms/{s}-lowerarm-scale-horiz-incr", .35); tgt(f"arms/{s}-lowerarm-scale-depth-incr", .35)
    tgt(f"legs/{s}-upperleg-muscle-incr", 1.0); tgt(f"legs/{s}-lowerleg-muscle-incr", 1.3); tgt(f"eyes/{s}-eye-scale-incr", .9); tgt(f"hands/{s}-hand-scale-incr", .5)
for n, w in (("torso/torso-muscle-pectoral-incr", 1.3), ("torso/torso-muscle-dorsi-incr", 1.3), ("torso/torso-scale-horiz-incr", .25), ("neck/neck-scale-horiz-incr", .5), ("neck/neck-scale-depth-incr", .4), ("chin/chin-width-incr", .6),
             ("chin/chin-prominent-incr", .5), ("chin/chin-bones-incr", .6), ("head/head-square", .4)):
    tgt(n, w)
TargetService.bake_targets(h)
rig = HumanService.add_builtin_rig(h, "mixamo")
rig.name = "Rig"
units = os.path.join(T, "expression", "units", "caucasian")
for f in sorted(os.listdir(units)):
    if f.endswith(".target.gz"):
        TargetService.load_target(h, os.path.join(units, f), weight=0.0, name=f[:-10])
for k in h.data.shape_keys.key_blocks[1:]:
    k.slider_max = 2.5
for m in list(h.modifiers):
    if m.type != "ARMATURE":
        h.modifiers.remove(m)
B = rig.data.bones


def P(n):
    return B["mixamorig:" + n].head_local.copy()


hips, neck, headz, knee, ankle, sh = P("Hips").z, P("Neck").z, P("Head").z, P("LeftLeg").z, P("LeftFoot").z, P("LeftArm")


# ---------- материалы ----------
def lin(x):
    return tuple(((int(x[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (1,)


class N:
    """Короткая запись для узлов материала."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()

    def n(self, kind, **kw):
        x = self.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def link(self, a, b):
        self.t.links.new(a, b)

    def light(self):
        """Освещённость, порезанная на ступени: 0 тень, 1 свет."""
        d, s, r = self.n("ShaderNodeBsdfDiffuse"), self.n("ShaderNodeShaderToRGB"), self.n("ShaderNodeValToRGB")
        d.inputs["Color"].default_value = (1, 1, 1, 1)
        r.color_ramp.interpolation = "CONSTANT"
        e = r.color_ramp.elements
        e[0].color = (0, 0, 0, 1); e[1].position = .33; e[1].color = (.72, .72, .72, 1)
        k = e.new(.80); k.color = (1, 1, 1, 1)
        self.link(d.outputs[0], s.inputs[0]); self.link(s.outputs[0], r.inputs[0])
        return r.outputs[0]

    def mix(self, f, a, b):
        x = self.n("ShaderNodeMix", data_type="RGBA")
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, str):
                x.inputs[i].default_value = lin(v)
            elif isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                self.link(v, x.inputs[i])
        return x.outputs[2]

    def attr(self, name, lo, hi=None):
        """1, если значение атрибута в [lo, hi]."""
        a, c = self.n("ShaderNodeAttribute", attribute_name=name), self.n("ShaderNodeMath", operation="GREATER_THAN")
        self.link(a.outputs["Fac"], c.inputs[0]); c.inputs[1].default_value = lo
        if hi is None:
            return c.outputs[0]
        d, e = self.n("ShaderNodeMath", operation="LESS_THAN"), self.n("ShaderNodeMath", operation="MULTIPLY")
        self.link(a.outputs["Fac"], d.inputs[0]); d.inputs[1].default_value = hi
        self.link(c.outputs[0], e.inputs[0]); self.link(d.outputs[0], e.inputs[1])
        return e.outputs[0]

    def out(self, col):
        em, o = self.n("ShaderNodeEmission"), self.n("ShaderNodeOutputMaterial")
        if isinstance(col, str):
            em.inputs[0].default_value = lin(col)
        else:
            self.link(col, em.inputs[0])
        self.link(em.outputs[0], o.inputs[0])
        return self.m


def toon(name, shade, base):
    n = N(name)
    return n.out(n.mix(n.light(), shade, base))


def line_mat():
    """Контур: видны только задние стенки раздутой оболочки."""
    n = N("Line")
    g, e, t, x, o = [n.n(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial")]
    e.inputs[0].default_value = lin("#1A1020")
    n.link(g.outputs["Backfacing"], x.inputs[0]); n.link(t.outputs[0], x.inputs[1]); n.link(e.outputs[0], x.inputs[2]); n.link(x.outputs[0], o.inputs[0])
    return n.m


b = N("Body")
L = b.light()
skin = b.mix(L, SKIN[1], SKIN[0])
col = b.mix(b.attr("sd_hair", 0), skin, b.mix(L, HAIR[1], HAIR[0]))
col = b.mix(b.attr("sd_tank", 0), col, b.mix(L, SHIRT[1], SHIRT[0]))
col = b.mix(b.attr("sd_tank", -.0035, .0015), col, "#1A1020")
col = b.mix(b.attr("sd_short", 0), col, b.mix(L, SHORTS[1], SHORTS[0]))
col = b.mix(b.attr("sd_short", -.0035, .0015), col, "#1A1020")
col = b.mix(b.attr("sd_mouth", 0), col, "#3A1020")
MBODY, MTEETH, MTONG, MLINE = b.out(col), N("Teeth").out("#F6F1E6"), N("Tongue").out("#A8404A"), line_mat()
MHAIR, MSHOE, MSOLE = toon("Hair", HAIR[1], HAIR[0]), toon("Shoe", SHOES[1], SHOES[0]), toon("Sole", "#A79FB5", "#F7F3EA")
h.data.materials.clear()
for m in (MBODY, MTEETH, MTONG):
    h.data.materials.append(m)

# ---------- что оставить от модели ----------
gi = {g.name: g.index for g in h.vertex_groups}
bm = bmesh.new(); bm.from_mesh(h.data)
dl = bm.verts.layers.deform.active


def grp(n):
    return {v for v in bm.verts if v[dl].get(gi[n], 0) > .5}


def vf(vs):
    return [f for f in bm.faces if all(v in vs for v in f.verts)]


eye = {}
for s in "lr":
    vs = [v.co.copy() for v in grp(f"helper-{s}-eye")]
    c = sum(vs, Vector()) / len(vs)
    eye[s] = (c, sum((v - c).length for v in vs) / len(vs))
bodyv = grp("body")
top = max(v.co.z for v in bodyv)
keep = {}
for n, mi in (("body", 0), ("helper-upper-teeth", 1), ("helper-lower-teeth", 1), ("helper-tongue", 2)):
    for f in vf(grp(n)):
        keep[f] = mi
footpts = {s: [v.co.copy() for v in bodyv if v.co.z < ankle + .045 and (v.co.x > 0) == (s == "l")] for s in "lr"}
for f, mi in keep.items():
    f.material_index = mi
drop = [f for f in bm.faces if f not in keep or all(v.co.z < ankle + .012 for v in f.verts)]
bmesh.ops.delete(bm, geom=drop, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(h.data); bm.free()
me = h.data
for p in me.polygons:
    p.use_smooth = True
print("EYE", eye, "TOP", round(top, 3), "SH", tuple(round(x, 3) for x in sh))


# ---------- границы одежды и волос: расстояние до края в каждой вершине ----------
def lerp(a, b, t):
    t = min(1, max(0, t))
    t = t * t * (3 - 2 * t)
    return a + (b - a) * t


hv = [v.co for v in me.vertices if v.co.z > headz + .06]
yf, yb = min(v.y for v in hv), max(v.y for v in hv)
tank, short, hair, push, mouth = [], [], [], [], []
mz = eye["l"][0].z - .080
for v in me.vertices:
    x, y, z = abs(v.co.x), v.co.y, v.co.z
    arm = lerp(.30, .145, (z - (sh.z - .20)) / .15) - x
    front = y < P("Neck").y
    nk = (neck - .125 + 1.15 * x if front else neck - .06 + .55 * x) - z
    a = min(arm, nk, z - (hips - .05))
    c = min(hips + .05 - z, z - (knee + .17), .33 - x)
    t = (y - yf) / (yb - yf)
    k = min(z - (top - lerp(.048, .175, (t - .12) / .62)), z - headz)
    mouth.append(min(.034 - x, .040 - abs(z - mz), y - (yf + .043), yf + .13 - y))
    tank.append(a); short.append(c); hair.append(k)
    push.append(max(0, min(1, max(a, 0) / .02)) * .45 + max(0, min(1, max(c, 0) / .02)) * lerp(1.0, .5, (z - knee - .17) / .22))
for n, d in (("sd_tank", tank), ("sd_short", short), ("sd_hair", hair), ("sd_mouth", mouth)):
    me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", d)
g = h.vertex_groups.new(name="cloth")
for i, w in enumerate(push):
    if w > 0:
        g.add([i], min(1, w), "REPLACE")


ink = h.vertex_groups.new(name="ink")         # у глаз и рта линия тоньше
for v in me.vertices:
    w = 1.0
    if v.co.z > headz - .02 and v.co.y < yf + .075 and hair[v.index] < 0:
        dm = min((v.co - eye["l"][0]).length, (v.co - eye["r"][0]).length, (v.co - Vector((0, yf + .03, eye["l"][0].z - .085))).length - .012)
        w = lerp(.12, 1.0, (dm - .030) / .03)
    ink.add([v.index], w, "REPLACE")


def outline(o, width):
    """Отдельная оболочка-контур с теми же костями и мимикой, тень не бросает."""
    k = o.copy()
    k.name = o.name + "_line"
    sc.collection.objects.link(k)
    for i, sl in enumerate(k.material_slots):
        sl.link = "OBJECT"; sl.material = MLINE
    d = k.modifiers.new("Line", "DISPLACE"); d.strength = width; d.mid_level = 0
    k.visible_shadow = False
    return k


cl = h.modifiers.new("Cloth", "DISPLACE"); cl.vertex_group = "cloth"; cl.strength = .016; cl.mid_level = 0
su = h.modifiers.new("Sub", "SUBSURF"); su.levels = su.render_levels = 1


def mesh_obj(name, bm, mats):
    d = bpy.data.meshes.new(name); bm.to_mesh(d); bm.free()
    for p in d.polygons:
        p.use_smooth = True
    for m in mats:
        d.materials.append(m)
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    return o


def to_head(o):
    """Жёстко на голову."""
    g = o.vertex_groups.new(name="mixamorig:Head"); g.add(range(len(o.data.vertices)), 1, "REPLACE")
    o.parent = rig; o.modifiers.new("Arm", "ARMATURE").object = rig


# ---------- кроссовки ----------
shoes = []
for s, side in (("l", "Left"), ("r", "Right")):
    bm = bmesh.new()
    for c in footpts[s]:
        bm.verts.new(c)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    o = mesh_obj("Shoe_" + side, bm, [MSHOE, MSOLE])
    rm = o.modifiers.new("R", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = .009
    sm = o.modifiers.new("S", "SMOOTH"); sm.iterations = 8; sm.factor = .6
    di = o.modifiers.new("D", "DISPLACE"); di.strength = .012; di.mid_level = 0
    bpy.context.view_layer.update()
    ev = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear(); o.data = ev
    for m in (MSHOE, MSOLE):
        if m.name not in [x.name for x in ev.materials if x]:
            ev.materials.append(m)
    zmin = min(v.co.z for v in ev.vertices)
    toe = P(side + "ToeBase")
    gf, gt = o.vertex_groups.new(name=f"mixamorig:{side}Foot"), o.vertex_groups.new(name=f"mixamorig:{side}ToeBase")
    for v in ev.vertices:
        v.co.z = max(v.co.z, zmin + .006)
        w = min(1, max(0, (toe.y - v.co.y) / .04 + .5))
        gf.add([v.index], 1 - w, "REPLACE"); gt.add([v.index], w, "REPLACE")
    for p in ev.polygons:
        p.use_smooth = True
        p.material_index = 1 if p.center.z < zmin + .030 else 0
    o.parent = rig; o.modifiers.new("Arm", "ARMATURE").object = rig
    shoes.append(o)
rig["sole"] = zmin + .006
print("SOLE", round(zmin + .006, 4), "ankle", round(ankle, 3))

# ---------- глаза ----------
MW, MI, MP, MG = N("EyeWhite").out("#FBF7F0"), N("Iris").out(H.get("eyes", "#2F6FB0")), N("Pupil").out("#120A16"), N("Glint").out("#FFFFFF")
for s in "lr":
    c, r = eye[s]
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=60, radius=r * .985)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(90), 3, "X"))
    for f in bm.faces:
        a = math.degrees(Vector((0, -1, 0)).angle(f.calc_center_median()))
        f.material_index = 2 if a < 13 else 1 if a < 27 else 2 if a < 30 else 0
    o = mesh_obj("Eye_" + s, bm, [MW, MI, MP])
    o.location = c
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=r * .13)
    gl = mesh_obj("Glint_" + s, bm, [MG]); gl.location = c + Vector((-.22 * r, -.93 * r, .32 * r))
    for k in (o, gl):
        k.parent = rig; k.parent_type = "BONE"; k.parent_bone = "mixamorig:Head"
        bone = B["mixamorig:Head"]
        k.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()

# ---------- волосы: крупные пряди ----------
random.seed(4)
src = [(v.co.copy(), v.normal.copy()) for v in me.vertices if hair[v.index] > .004 and abs(v.co.x) < .095]
random.shuffle(src)
roots = []
for c, n in src:
    if all((c - q[0]).length > .026 for q in roots):
        roots.append((c, n))
bm = bmesh.new()
for c, n in roots:
    t = (c.y - yf) / (yb - yf)
    up = max(0, n.z)
    d = (n * .55 + Vector((0, .75, .55 * (1 - t))) + Vector((random.uniform(-.2, .2), 0, random.uniform(-.1, .2)))).normalized()
    ln = (.035 + .060 * up * (1.1 - .6 * t)) * random.uniform(.85, 1.2)
    rad = .019 + .006 * up
    e1 = n.cross(d)
    e1 = e1.normalized() if e1.length > .05 else Vector((1, 0, 0))
    rings, K = [], 6
    for i in range(K):
        q = i / K
        dirq = (n * (1 - q) + d * q).normalized()
        ctr = c - n * .008 + dirq * ln * q + Vector((0, .012, -.012)) * q * q
        e2 = dirq.cross(e1).normalized()
        rr = rad * (1 - q ** 1.6)
        rings.append([bm.verts.new(ctr + (e1 * math.cos(a) + e2 * math.sin(a) * .7) * rr) for a in [j * math.tau / 8 for j in range(8)]])
    tip = bm.verts.new(c + d * ln + Vector((0, .012, -.012)))
    for a, b2 in zip(rings, rings[1:]):
        for j in range(8):
            bm.faces.new((a[j], a[(j + 1) % 8], b2[(j + 1) % 8], b2[j]))
    for j in range(8):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % 8], tip))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
hr = mesh_obj("HairMesh", bm, [MHAIR]); to_head(hr)
print("TUFTS", len(roots))

# ---------- брови: полоски, приклеенные к коже ----------
bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons if p.material_index == 0])
brows = []
for s, sx in (("l", 1), ("r", -1)):
    c, r = eye[s]
    bm = bmesh.new(); rows = []
    for i in range(13):
        q = i / 12
        x = abs(c.x) + (-.023 + .050 * q)
        zc = c.z + .0235 + .0085 * math.sin(q * 2.6) - .004 * q
        th = .0062 * (1 - q) ** .5 + .0012
        row = []
        for j in range(4):
            z = zc + th * (j / 1.5 - 1)
            hit = bvh.ray_cast(Vector((sx * x, -1, z)), Vector((0, 1, 0)))
            row.append(bm.verts.new((hit[0] + hit[1] * .0035) if hit[0] else Vector((sx * x, c.y - r, z))))
        rows.append(row)
    for a, b2 in zip(rows, rows[1:]):
        for j in range(3):
            bm.faces.new((a[j], a[j + 1], b2[j + 1], b2[j]))
    o = mesh_obj("Brow_" + s, bm, [N("BrowM").out("#2A1620")])
    sd = o.modifiers.new("SD", "SURFACE_DEFORM"); sd.target = h; o.parent = rig
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.context.view_layer.update()
    bpy.ops.object.surfacedeform_bind(modifier="SD")
    print("BROW bound", sd.is_bound)
    o.select_set(False)
    brows.append(o)

lines = [outline(h, .0052), outline(hr, .0038)] + [outline(o, .0045) for o in shoes]

lines[0].modifiers["Line"].vertex_group = "ink"

# ---------- свет, камера, проверка ----------
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.3; sun.data.angle = 0; sun.rotation_euler = (math.radians(50), 0, math.radians(-38))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .62, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .08
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); cam.data.clip_start = .01
sc.collection.objects.link(cam); sc.camera = cam
try:
    sc.render.engine = "BLENDER_EEVEE"
except TypeError:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 640, 800
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hero.blend"))
with open(os.path.join(OUT, "hero.json"), "w", encoding="utf-8") as fh:
    json.dump(H, fh, sort_keys=True)


def shot(name, loc, at, lens=50):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name); sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


kb = me.shape_keys.key_blocks


def face(**k):
    for x in kb[1:]:
        x.value = 0
    for n, v in k.items():
        n = n.replace("_", "-")
        for q in ([n] if n in kb else [n.replace("LR", "left"), n.replace("LR", "right")]):
            kb[q].value = v


shot("t1.png", (1.3, -4.2, 1.35), (0, 0, .95), 62)
shot("t2.png", (-1.9, 3.9, 1.5), (0, 0, .95), 62)
F = ((.42, -1.0, top - .10), (0, -.02, top - .13), 62)
shot("t3.png", *F)
face(eyebrows_LR_down=2.2, eye_LR_slit=.25, mouth_open=.55, mouth_retraction=.7, mouth_upward_retraction=.8, nose_LR_elevation=.9, nose_LR_dilatation=.7)
shot("t4.png", *F)
face(eyebrows_LR_up=2, eyebrows_LR_inner_up=1, eye_LR_opened_up=1.5, mouth_open=.8)
shot("t5.png", *F)
face(mouth_corner_puller=1, eye_LR_slit=.1, eyebrows_left_up=2.2, eyebrows_right_down=1.4)
shot("t6.png", *F)
