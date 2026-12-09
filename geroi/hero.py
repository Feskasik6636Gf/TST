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
RACE = H.get("race", {"asian": 0., "caucasian": 1., "african": 0.})
h = HumanService.create_human(macro_detail_dict={"gender": 1.0, "age": H.get("age", .5), "muscle": H.get("muscle_macro", .4 + .6 * MU), "weight": H.get("weight", .6),
                                                 "proportions": H.get("proportions", .95), "height": H.get("height", .62), "cupsize": .5, "firmness": .5, "race": RACE})
h.name = "Hero"


def tgt(rel, w, name=None):
    TargetService.load_target(h, os.path.join(T, rel + ".target.gz"), weight=w * MU if "muscle" in rel else w, name=name)


if H.get("base_targets", True):
    for s in "lr":
        tgt(f"arms/{s}-upperarm-muscle-incr", 1.5); tgt(f"arms/{s}-upperarm-shoulder-muscle-incr", 1.4); tgt(f"arms/{s}-lowerarm-muscle-incr", 1.3)
        tgt(f"arms/{s}-lowerarm-scale-horiz-incr", .35); tgt(f"arms/{s}-lowerarm-scale-depth-incr", .35)
        tgt(f"legs/{s}-upperleg-muscle-incr", 1.0); tgt(f"legs/{s}-lowerleg-muscle-incr", 1.3); tgt(f"eyes/{s}-eye-scale-incr", .9); tgt(f"hands/{s}-hand-scale-incr", .5)
    for n, w in (("torso/torso-muscle-pectoral-incr", 1.3), ("torso/torso-muscle-dorsi-incr", 1.3), ("torso/torso-scale-horiz-incr", .25), ("neck/neck-scale-horiz-incr", .5), ("neck/neck-scale-depth-incr", .4), ("chin/chin-width-incr", .6),
                 ("chin/chin-prominent-incr", .5), ("chin/chin-bones-incr", .6), ("head/head-square", .4)):
        tgt(n, w)
for i, (rel, w) in enumerate(H.get("targets", [])):      # свои пропорции героя
    TargetService.load_target(h, os.path.join(T, rel + ".target.gz"), weight=w, name=f"own{i}")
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


PACK = {'sd_delt': 'pk_cont.0', 'sd_delt_w': 'pk_cont.1', 'sd_jaw': 'pk_cont.2', 'sd_jaw_w': 'pk_cont.3', 'sd_hair': 'pk_head.0', 'sd_beard': 'pk_head.1', 'sd_mouth': 'pk_head.2', 'sd_ao': 'pk_head.3', 'sd_hem': 'pk_trim.0', 'sd_stripe': 'pk_trim.1', 'sd_band': 'pk_trim.2', 'sd_glove': 'pk_trim.3', 'sd_trim': 'pk_top.0', 'sd_yoke': 'pk_top.1', 'sd_zip': 'pk_top.2', 'sd_sock': 'pk_top.3'}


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
        sf = H.get("soft", .035)                     # ширина мягкого перехода между тонами
        r.color_ramp.interpolation = "EASE" if sf else "CONSTANT"
        e = r.color_ramp.elements
        e[0].color = (0, 0, 0, 1); e[0].position = .33 - sf; e[1].position = .33 + sf * .2; e[1].color = (.72, .72, .72, 1)
        k = e.new(.80 - sf); k.color = (.72, .72, .72, 1)
        k = e.new(.80 + sf * .2); k.color = (1, 1, 1, 1)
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

    def src(self, name):
        """Сокет со значением атрибута; имена из PACK лежат по 4 в одном цветовом атрибуте (лимит EEVEE)."""
        name = PACK.get(name, name)
        if "." not in name:
            return self.n("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]
        base, i = name.split("."); i = int(i)
        if not hasattr(self, "_sep"):
            self._sep = {}
        if base not in self._sep:
            a = self.n("ShaderNodeAttribute", attribute_name=base)
            sp = self.n("ShaderNodeSeparateColor"); self.link(a.outputs["Color"], sp.inputs[0])
            self._sep[base] = (a, sp)
        a, sp = self._sep[base]
        return a.outputs["Alpha"] if i == 3 else sp.outputs[i]

    def attr(self, name, lo, hi=None):
        """1, если значение атрибута в [lo, hi]."""
        fa = self.src(name)
        c = self.n("ShaderNodeMath", operation="GREATER_THAN")
        self.link(fa, c.inputs[0]); c.inputs[1].default_value = lo
        if hi is None:
            return c.outputs[0]
        d, e = self.n("ShaderNodeMath", operation="LESS_THAN"), self.n("ShaderNodeMath", operation="MULTIPLY")
        self.link(fa, d.inputs[0]); d.inputs[1].default_value = hi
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
INK = "#1A1020"


def tone(k, light, shade=None):
    v = pair(k, light, shade or light) if isinstance(H.get(k, light), (str, list)) else [light, shade or light]
    return b.mix(L, v[1], v[0])


def layer(col, attr, k, edge=False, lo=0):
    col = b.mix(b.attr(attr, lo), col, tone(k, "#FFFFFF"))
    if edge:
        col = b.mix(b.attr(attr, -.0035, .0015), col, INK)
    return col


col = b.mix(L, SKIN[1], SKIN[0])
if H.get("hair_style", "spiky") != "bald":
    col = b.mix(b.attr("sd_hair", 0), col, b.mix(L, HAIR[1], HAIR[0]))
_m = b.n("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
b.link(b.src("sd_ao"), _m.inputs[0]); b.link(col, _m.inputs[6]); _m.inputs[7].default_value = lin(H.get("ao_color", "#B8909A"))
col = _m.outputs[2]
def contour(col, dname, wname, width):
    ab, mw, sub, lt = (b.n("ShaderNodeMath", operation=o) for o in ("ABSOLUTE", "MULTIPLY", "SUBTRACT", "LESS_THAN"))
    b.link(b.src(dname), ab.inputs[0]); b.link(b.src(wname), mw.inputs[0]); mw.inputs[1].default_value = width
    b.link(ab.outputs[0], sub.inputs[0]); b.link(mw.outputs[0], sub.inputs[1]); b.link(sub.outputs[0], lt.inputs[0]); lt.inputs[1].default_value = 0
    return b.mix(lt.outputs[0], col, INK)


LW = H.get("line_w", .0065)
col = contour(col, "sd_delt", "sd_delt_w", LW)
col = contour(col, "sd_jaw", "sd_jaw_w", LW * .8)
for a, k, e in (("sd_beard", "beard", False), ("sd_glove", "gloves", True), ("sd_sock", "socks", True)):
    if k in H:
        col = layer(col, a, k, e)
def _top(col):
    if H.get("top", "tank") != "none":
        col = layer(col, "sd_tank", "shirt", True)
        for a, k in (("sd_trim", "trim"), ("sd_yoke", "yoke"), ("sd_zip", "zip")):
            if k in H:
                col = layer(col, a, k)
    return col


def _bot(col):
    if H.get("bottom", "shorts") != "none":
        col = layer(col, "sd_short", "shorts", True)
        for a, k in (("sd_hem", "hem"), ("sd_stripe", "stripe")):
            if k in H:
                col = layer(col, a, k)
    return col


col = _top(_bot(col)) if H.get("top_over") else _bot(_top(col))
for a, k in (("sd_belt", "belt"), ("sd_band", "bands")):
    if k in H:
        col = layer(col, a, k, True)
col = b.mix(b.attr("sd_mouth", 0), col, "#3A1020")
MBODY, MTEETH, MTONG, MLINE = b.out(col), N("Teeth").out("#F6F1E6"), N("Tongue").out("#A8404A"), line_mat()
MHAIR, MSHOE, MSOLE = toon("Hair", HAIR[1], HAIR[0]), toon("Shoe", SHOES[1], SHOES[0]), toon("Sole", *pair("sole", "#F7F3EA", "#A79FB5")[::-1])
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
for side, (ua, fa, ha, dl) in H.get("arm_inflate", {}).items():
    gmap = {g.index: g.name for g in h.vertex_groups}
    for v in me.vertices:
        w = {gmap.get(g.group, ""): g.weight for g in v.groups}
        d = ua * w.get(f"mixamorig:{side}Arm", 0) + fa * w.get(f"mixamorig:{side}ForeArm", 0) + ha * w.get(f"mixamorig:{side}Hand", 0) + dl * w.get(f"mixamorig:{side}Shoulder", 0)
        if d:
            v.co += v.normal * d
me.update()
print("EYE", eye, "TOP", round(top, 3), "SH", tuple(round(x, 3) for x in sh))


# ---------- границы одежды, волос, бороды: расстояние до края в каждой вершине ----------
def lerp(a, b, t):
    t = min(1, max(0, t))
    t = t * t * (3 - 2 * t)
    return a + (b - a) * t


hv = [v.co for v in me.vertices if v.co.z > headz + .06]
yf, yb = min(v.y for v in hv), max(v.y for v in hv)
mz = eye["l"][0].z - .080
ez = eye["l"][0].z
SHL, HDL = P("LeftArm"), P("LeftHand")
ARML = (HDL - SHL).length
TOP_, BOT_ = H.get("top", "tank"), H.get("bottom", "shorts")
CUT = {"shorts": knee + .17, "knee": knee + .04, "capri": knee - .20, "long": ankle + .025}.get(BOT_, knee + .17) + H.get("cut_shift", 0)
LOW = hips + H.get("top_low", -.05)
WAIST = hips + H.get("waist", .05)
_t = None
REG = {k: [] for k in ("sd_delt", "sd_delt_w", "sd_jaw", "sd_jaw_w", "sd_ao", "sd_tank", "sd_short", "sd_hair", "sd_mouth", "sd_beard", "sd_glove", "sd_sock", "sd_trim", "sd_yoke", "sd_zip",
                       "sd_hem", "sd_stripe", "sd_belt", "sd_band")}
hair, push = REG["sd_hair"], []
PF = Vector((0, yf + .065, mz - .088))            # шов головы: под подбородком -> основание черепа
PB = Vector((0, yb, headz + .035))
_t = PB - PF
NH = Vector((0, -_t.z, _t.y)).normalized()
OFF = -1.0
GN = {g.index: g.name for g in h.vertex_groups}
def armw(v):
    return sum(g.weight for g in v.groups if any(k in GN.get(g.group, "") for k in ("LeftArm", "RightArm", "ForeArm", "LeftHand", "RightHand")))
for v in me.vertices:
    xs, y, z = v.co.x, v.co.y, v.co.z
    x, sg = abs(xs), (1 if xs >= 0 else -1)
    shp, hdp = Vector((sg * SHL.x, SHL.y, SHL.z)), Vector((sg * HDL.x, HDL.y, HDL.z))
    dr = (hdp - shp).normalized()
    t = (v.co - shp).dot(dr) / ARML
    rad = ((v.co - shp) - dr * t * ARML).length
    isarm = armw(v) > .5
    wrist = (1 - t) * ARML                          # до запястья по руке, <0 на кисти
    front = y < P("Neck").y
    nk = (neck - H.get("neck_depth", .125) + (H.get("neck_u", 0) * x * x if H.get("neck_u") else 1.15 * x) if front else neck - .06 + .55 * x) - z
    hole = lerp(.30, .145, (z - (sh.z - .20)) / .15) - x
    # швы: рука вставлена в плечо, голова сидит на шее
    # дельта: щиток на внешней стороне плеча, мыс вниз к середине плеча руки
    SJ = Vector((sg * SHL.x, SHL.y, SHL.z))
    u0 = (Vector((0, 0, 1)) - dr * dr.z).normalized()
    f0 = dr.cross(u0) * sg
    rv = (v.co - SJ) - dr * t * ARML
    phi = math.degrees(math.atan2(rv.dot(f0), rv.dot(u0)))
    PH = H.get("delt_span", 105)
    q = min(1, abs(phi) / PH)
    tb = H.get("delt_top", .04) + H.get("delt_len", .34) * math.cos(q * math.pi / 2) ** .8
    ft = (t - tb) * ARML                                  # низ щитка: мыс к середине плеча
    fp = (abs(phi) - PH) / 57.3 * max(rad, .05)           # передний и задний край: вверх к ключице
    fd = max(ft, fp)
    wt = ((1 - .45 * q) * lerp(0, 1, (t + .16) / .12) * lerp(H.get("delt_back", .55), 1, (phi + 25) / 50)
          * lerp(1, 0, (rad - .12) / .05) * lerp(1, 0, (t - .45) / .1) * lerp(1, 0, (abs(phi) - PH - 10) / 25)
          * max(lerp(0, 1, (armw(v) - .1) / .2), lerp(0, 1, (x - SHL.x + .05) / .03)))
    REG["sd_delt"].append(fd); REG["sd_delt_w"].append(wt)
    ao = (1 - ft / .045) * wt if 0 < ft < .045 and abs(phi) < PH else 0
    bulge = max(0, min(1, -fd / .035)) * wt
    # челюсть над шеей: линия спереди, к ушам тает
    dh = (v.co - PF).dot(NH)
    rr = Vector((v.co.x, v.co.y - (yf + yb) / 2, 0))
    fc = -rr.y / rr.length if rr.length > 1e-4 else 0
    wj = max(0, (fc - .15) / .85) ** .7
    wj *= lerp(1, 0, (x - .09) / .03) * lerp(0, 1, (z - neck + .06) / .03) * lerp(1, 0, (z - ez) / .03)
    REG["sd_jaw"].append(dh); REG["sd_jaw_w"].append(wj)
    if -.035 < dh < 0:
        ao = max(ao, (1 + dh / .035) * wj)
    REG["sd_ao"].append(min(1, ao))
    # верх
    if TOP_ == "tank":
        a = OFF if isarm else min(hole, nk, z - LOW)
        if "strap_x" in H and not isarm:                # лямки через трапеции
            a = max(a, min(H.get("strap_w", .022) - abs(x - H["strap_x"]), z - LOW))
    elif TOP_ == "one":                             # на одно плечо: закрыто левое (+x)
        k = (neck - sh.z + .17) / .26
        diag = (sh.z - .17 + (xs + .20) * k) - z
        a = OFF if isarm else min(diag, nk, z - LOW, hole if xs > 0 else 1)
    elif TOP_ == "long":
        a = wrist - .012 if isarm else min(nk, z - LOW)
    else:
        a = OFF
    REG["sd_tank"].append(a)
    REG["sd_trim"].append(min(a, .011 - a))
    yk = (.17 - t) * ARML if isarm else z - (sh.z - .085)
    yk = max(yk, (.05 - wrist) if isarm else OFF)
    REG["sd_yoke"].append(min(a, yk))
    REG["sd_zip"].append(min(a, .0035 - x, -1 if not front else 1, (sh.z - .085) - z))
    # низ
    c = OFF if isarm else min(WAIST - z, z - CUT, .33 - x)
    REG["sd_short"].append(c)
    REG["sd_hem"].append(min(c, .016 - (z - CUT)))
    REG["sd_stripe"].append(min(c, v.normal.x * sg - .86, hips - .04 - z))
    REG["sd_belt"].append(OFF if isarm else min(H.get("belt_w", .034) - abs(z - (hips + .075)), .33 - x))
    nearh = t > .7 and rad < .2
    REG["sd_band"].append(min(wrist - .005, .055 - wrist) if nearh else OFF)
    REG["sd_glove"].append(.005 - wrist if nearh else OFF)
    REG["sd_sock"].append((ankle + H.get("sock_h", .10)) - z)
    # голова
    tt = (y - yf) / (yb - yf)
    hair.append(min(z - (top - lerp(.048, .175, (tt - .12) / .62) - H.get("hair_low", 0)), z - headz))
    REG["sd_mouth"].append(min(.034 - x, .040 - abs(z - mz), y - (yf + .043), yf + .13 - y))
    btop = lerp(mz + .016, ez - .045, (x - .030) / .045)
    REG["sd_beard"].append(min(btop - z, (v.co - PF).dot(NH) - .004, .098 - x, (yf + .115) - y, max(abs(z - mz) - .010, x - .030)) if "beard" in H else OFF)
    bag = H.get("baggy", 1.0)
    pv = max(0, min(1, max(a, 0) / .02)) * .45 + max(0, min(1, max(c, 0) / .02)) * lerp(1.0, .5, (z - knee - .17) / .22) * bag
    pv = max(pv, bulge * H.get("delt_bulge", .7))
    if "beard" in H and REG["sd_beard"][-1] > 0:
        pv += .35 * min(1, REG["sd_beard"][-1] / .015)
    if "belt" in H and REG["sd_belt"][-1] > 0:
        pv = max(pv, .95)
    if "bands" in H and REG["sd_band"][-1] > 0:
        pv = max(pv, .55)
    if "socks" in H and REG["sd_sock"][-1] > 0 and z > ankle:
        pv = max(pv, .25)
    push.append(pv)
tank, short, mouth = REG["sd_tank"], REG["sd_short"], REG["sd_mouth"]
packs = {}
for n, d in REG.items():
    if n in PACK:
        base, i = PACK[n].split(".")
        packs.setdefault(base, [[0.0] * len(d) for _ in range(4)])[int(i)] = d
    else:
        me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", d)
for base, ch in packs.items():
    flat = [c for q in zip(*ch) for c in q]
    me.attributes.new(base, "FLOAT_COLOR", "POINT").data.foreach_set("color", flat)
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

# ---------- волосы: стиль из scene.json ----------
HS = H.get("hair_style", "spiky")
random.seed(H.get("seed", 4))
hcv = [v.co for v in me.vertices if hair[v.index] > 0]
HC = Vector((0, (yf + yb) / 2, ez + .01))
RH = max(((c - HC).length for c in hcv), default=.11)


def tube(bm, pts, rads, k=8, flat=.75):
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        e1 = d.cross(Vector((0, 0, 1)))
        e1 = e1.normalized() if e1.length > .1 else d.cross(Vector((1, 0, 0))).normalized()
        e2 = d.cross(e1).normalized()
        rings.append([bm.verts.new(p + (e1 * math.cos(a) + e2 * math.sin(a) * flat) * rads[i]) for a in [j * math.tau / k for j in range(k)]])
    for a, b2 in zip(rings, rings[1:]):
        for j in range(k):
            bm.faces.new((a[j], a[(j + 1) % k], b2[(j + 1) % k], b2[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def outside(p, gap=.012):
    """Прядь не уходит внутрь головы: сфера сверху, цилиндр ниже глаз."""
    if p.z > HC.z:
        d = p - HC
        return HC + d.normalized() * max(d.length, RH + gap) if d.length > 1e-4 else p
    q = Vector((p.x - HC.x, p.y - HC.y, 0))
    r = (RH + gap) * lerp(1, .72, (HC.z - p.z) / .16)
    return p + q.normalized() * (r - q.length) if q.length < r and q.length > 1e-4 else p


def roots(thr, xmax, gap):
    src = [(v.co.copy(), v.normal.copy()) for v in me.vertices if hair[v.index] > thr and abs(v.co.x) < xmax]
    random.shuffle(src)
    out = []
    for c, n in src:
        if all((c - q[0]).length > gap for q in out):
            out.append((c, n))
    return out


bm = bmesh.new()
if HS in ("spiky", "pomp"):
    for c, n in roots(.004, .095, .026 if HS == "spiky" else .022):
        t = (c.y - yf) / (yb - yf)
        up = max(0, n.z)
        if HS == "spiky":
            d = (n * .55 + Vector((0, .75, .55 * (1 - t))) + Vector((random.uniform(-.2, .2), 0, random.uniform(-.1, .2)))).normalized()
            ln = (.035 + .060 * up * (1.1 - .6 * t)) * random.uniform(.85, 1.2)
            rad = .019 + .006 * up
        else:                                       # кок: спереди вверх и вперёд, сзади зачёсано назад
            d = (n * .45 + Vector((random.uniform(-.08, .08), -.30 + 1.1 * t, 1.0 - .8 * t))).normalized()
            ln = (.035 + .085 * up * (1 - t) ** 1.3) * random.uniform(.9, 1.1)
            rad = .021 + .006 * up
        pts = [c - n * .008 + (n * (1 - q) + d * q).normalized() * ln * q + Vector((0, .012, -.012)) * q * q for q in [i / 6 for i in range(7)]]
        tube(bm, pts, [rad * max(.06, 1 - (i / 6) ** 1.6) for i in range(7)])
elif HS == "flat":                                  # площадка: пряди строго вверх до одной высоты
    ztop = top + H.get("flat_h", .075)
    for c, n in roots(.0, .11, .02):
        p0 = c - n * .01
        side = Vector((n.x, n.y, 0)) * H.get("flat_side", .035)
        pts = [p0 + side * (i / 5) ** .5 + Vector((0, 0, (ztop - p0.z) * i / 5)) for i in range(6)]
        tube(bm, pts, [.022] * 6, 8, .95)
elif HS == "long":                                  # длинные пряди до плеч, хвост, чёлка набок
    ln = H.get("hair_len", .26)
    for c, n in roots(.0, .2, .021):
        t = (c.y - yf) / (yb - yf)
        sgx = (1 if c.x > 0 else -1) if abs(c.x) > .008 else random.choice((-1, 1))
        fr = t < .3
        part = c.x > -.02 and fr                    # чёлка падает на правую сторону лица
        L = ln * random.uniform(.8, 1.08) * (.62 if fr else 1)
        pts = []
        for i in range(9):
            q = i / 8
            p = c + n * (.010 + .006 * q) + Vector((0, 0, -L * q))
            if fr:
                p += Vector((sgx * (.07 if not part else -.03) * q ** .7, .05 * q, .02 * q))
            p += Vector((0, .025 * q * (1 - t), 0))
            pts.append(outside(p, .010 + .004 * q))
        tube(bm, pts, [.017 * (1 - .55 * (i / 8)) for i in range(9)], 6, .55)
    pt = [Vector((0, yb + .005, ez + .03)), Vector((0, yb + .035, ez - .06)), Vector((0, yb + .05, neck - .02)), Vector((0, yb + .045, sh.z - .06)), Vector((0, yb + .035, sh.z - .16))]
    tube(bm, pt, [.032, .036, .03, .022, .012], 10, .85)
hr = None
if len(bm.verts):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hr = mesh_obj("HairMesh", bm, [MHAIR]); to_head(hr)
else:
    bm.free()
print("HAIR", HS)

# ---------- пряжка ремня ----------
buck = []
if "buckle" in H:
    bz = hips + .075
    fy = min((v.co.y for v in me.vertices if abs(v.co.x) < .02 and abs(v.co.z - bz) < .012), default=-.12)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=.034)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(90), 3, "X"))
    r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, .012, 0))
    MBK = toon("Buckle", *pair("buckle", "#E9EEF2", "#8C93A8")[::-1])
    o = mesh_obj("Buckle", bm, [MBK]); o.location = (0, fy - .03, bz)
    bpy.context.view_layer.update()
    gq = o.vertex_groups.new(name="mixamorig:Hips"); gq.add(range(len(o.data.vertices)), 1, "REPLACE")
    o.parent = rig; o.modifiers.new("Arm", "ARMATURE").object = rig
    buck.append(o)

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
    o = mesh_obj("Brow_" + s, bm, [N("BrowM").out(H.get("brows", "#2A1620"))])
    sd = o.modifiers.new("SD", "SURFACE_DEFORM"); sd.target = h; o.parent = rig
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.context.view_layer.update()
    bpy.ops.object.surfacedeform_bind(modifier="SD")
    print("BROW bound", sd.is_bound)
    o.select_set(False)
    brows.append(o)

lines = [outline(h, .0052)] + ([outline(hr, .0038)] if hr else []) + [outline(o, .0045) for o in shoes + buck]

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
face()
shot("t7.png", (.75, -1.5, sh.z + .05), (.22, 0, sh.z - .08), 50)
shot("t8.png", (0, -2.6, top - .35), (0, 0, top - .40), 50)
