"""Силач с нуля, без MPFB. Тело из мягких мышечных форм (метаболы), руки и голова отдельными деталями,
одежда отдельными мешами, cel-шейдер в 3 тона, контуры Line Art.
Запуск: blender -b --python build.py -- OUT_DIR [preview|final]"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Quaternion

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = A[0] if A else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
MODE = A[1] if len(A) > 1 else "preview"
POSE = A[2] if len(A) > 2 else "stand"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
CHAR = bpy.data.collections.new("Char"); sc.collection.children.link(CHAR)
K = 1 / 0.575                                   # размер метабола -> половина ширины формы


def lin(h):
    return tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (1,)


# ---------------------------------------------------------------- материалы: cel в 3 тона, мягкий переход
def toon(name, light, shade, mid=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear(); n = t.nodes.new
    d, s, r, o = n("ShaderNodeBsdfDiffuse"), n("ShaderNodeShaderToRGB"), n("ShaderNodeValToRGB"), n("ShaderNodeOutputMaterial")
    em = n("ShaderNodeEmission")
    r.color_ramp.interpolation = "EASE"
    e = r.color_ramp.elements
    mid = mid or tuple((a * .55 + b * .45) for a, b in zip(lin(light), lin(shade)))
    e[0].position, e[0].color = .30, lin(shade)
    e[1].position, e[1].color = .37, mid
    k = e.new(.74); k.color = mid
    k = e.new(.80); k.color = lin(light)
    L = t.links.new
    L(d.outputs[0], s.inputs[0]); L(s.outputs[0], r.inputs[0])
    # ободок (как в Panda-Toon-Shader): край силуэта на светлой стороне чуть светлее
    lw, rr, mk, mx = n("ShaderNodeLayerWeight"), n("ShaderNodeValToRGB"), n("ShaderNodeMath"), n("ShaderNodeMix")
    lw.inputs[0].default_value = .35
    rr.color_ramp.interpolation = "EASE"
    rr.color_ramp.elements[0].position, rr.color_ramp.elements[1].position = .55, .7
    mk.operation = "MULTIPLY"; mk.inputs[1].default_value = .0
    lt = n("ShaderNodeMath"); lt.operation = "MULTIPLY"
    rl = n("ShaderNodeValToRGB"); rl.color_ramp.elements[0].position, rl.color_ramp.elements[1].position = .35, .6
    mx.data_type = "RGBA"; mx.blend_type = "SCREEN"
    mx.inputs[7].default_value = tuple(min(1, c * 1.0) for c in lin(light)[:3]) + (1,)
    L(lw.outputs["Facing"], rr.inputs[0]); L(s.outputs[0], rl.inputs[0])
    L(rr.outputs[0], lt.inputs[0]); L(rl.outputs[0], lt.inputs[1])
    sc = n("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = .45
    L(lt.outputs[0], sc.inputs[0]); L(sc.outputs[0], mx.inputs[0])
    L(r.outputs[0], mx.inputs[6]); L(mx.outputs[2], em.inputs[0]); L(em.outputs[0], o.inputs[0])
    t.nodes.remove(mk)
    return m


def flat(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    em, o = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
    em.inputs[0].default_value = lin(col); t.links.new(em.outputs[0], o.inputs[0])
    return m


M = dict(
    skin=toon("Skin", "#F4C7A1", "#C47F66"), hair=toon("Hair", "#A9452B", "#6A2618"), beard=toon("Beard", "#93402A", "#5E2318"),
    brow=flat("Brow", "#6A2618"), white=flat("EyeWhite", "#FBF7F0"), iris=flat("Iris", "#3B2418"), glint=flat("Glint", "#FFFFFF"),
    mouth=flat("Mouth", "#5A1C22"), teeth=flat("Teeth", "#F6F1E6"),
    tank=toon("Tank", "#2F5FD0", "#1B2F80"), shorts=toon("Shorts", "#2F5FD0", "#1B2F80"), hem=toon("Hem", "#F4F1EA", "#B8B3C6"),
    belt=toon("Belt", "#80502F", "#45281C"), buckle=toon("Buckle", "#EEF1F4", "#8C93A8"), band=toon("Band", "#F3C431", "#A87A1C"),
    wrap=toon("Wrap", "#F7F5F1", "#BDB8C9"), sock=toon("Sock", "#F7F5F1", "#BDB8C9"), shoe=toon("Shoe", "#F6F6F2", "#AAA7BD"),
    sole=toon("Sole", "#3F63C8", "#22357A"),
)


# ---------------------------------------------------------------- лепка формами
def blob(mb, c, r, axis=None, stiff=2.0, neg=False):
    """Эллипсоид с полуосями r; axis: направление длинной оси (z формы)."""
    e = mb.elements.new(); e.type = "ELLIPSOID"; e.co = c; e.radius = 1; e.stiffness = stiff
    e.size_x, e.size_y, e.size_z = (v * K for v in r)
    if axis is not None:
        e.rotation = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    e.use_negative = neg
    return e


def limb(mb, a, b, rx, ry, stiff=2.0, extra=1.0):
    a, b = Vector(a), Vector(b)
    blob(mb, (a + b) / 2, (rx, ry, (b - a).length / 2 * extra), b - a, stiff)


def sculpt(name, build, res=.009, smooth=6, mat=None, voxel=None):
    """Формы -> один гладкий меш."""
    mb = bpy.data.metaballs.new(name); mb.resolution = mb.render_resolution = res; mb.threshold = .6
    o = bpy.data.objects.new(name + "_mb", mb); sc.collection.objects.link(o)
    build(mb)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o); bpy.data.metaballs.remove(mb)
    me.name = name
    ob = bpy.data.objects.new(name, me); CHAR.objects.link(ob)
    if voxel:
        rm = ob.modifiers.new("R", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = voxel
    if smooth:
        sm = ob.modifiers.new("S", "SMOOTH"); sm.factor = .5; sm.iterations = smooth
    apply_all(ob)
    for p in ob.data.polygons:
        p.use_smooth = True
    if mat:
        ob.data.materials.append(mat)
    return ob


def apply_all(ob):
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = ob.data; ob.modifiers.clear(); ob.data = me; me.name = old.name
    bpy.data.meshes.remove(old)


S = (1, -1)  # левая сторона персонажа +x, правая -x; лицом к -y

# ---------------------------------------------------------------- тело: туловище, шея, ноги
def body(mb):
    """Пропорции сняты с референса (analiz/ANALIZ.md): длинный прямой торс, мощные трапеции, толстые бёдра."""
    blob(mb, (0, .01, .86), (.175, .115, .12))                         # таз
    blob(mb, (0, -.015, .98), (.16, .10, .10))                      # низ живота
    blob(mb, (0, 0, 1.08), (.178, .115, .10))                          # талия под поясом
    blob(mb, (0, 0, 1.22), (.20, .13, .14))                         # рёбра
    blob(mb, (0, 0, 1.38), (.235, .13, .11))                          # грудная клетка
    blob(mb, (0, .07, 1.34), (.20, .07, .16))                        # спина
    blob(mb, (0, .015, 1.64), (.088, .082, .13))                     # толстая короткая шея
    for s in S:
        blob(mb, (s * .10, -.075, 1.37), (.11, .06, .075))           # грудные
        blob(mb, (s * .17, .03, 1.29), (.075, .085, .13))             # широчайшие
        limb(mb, (s * .065, .05, 1.615), (s * .27, .015, 1.545), .06, .058)  # трапеция: от уха косо к плечу
        blob(mb, (s * .15, .05, 1.555), (.10, .065, .06))
        blob(mb, (s * .25, .01, 1.50), (.07, .08, .065))             # верх плеча под дельту
        blob(mb, (s * .04, -.03, 1.66), (.028, .028, .07), (-s * .3, -.2, 1))  # кивательные мышцы
        blob(mb, (s * .09, .07, .84), (.10, .08, .10))               # ягодицы
        limb(mb, (s * .13, 0, .82), (s * .14, -.01, .48), .098, .105)  # бедро
        blob(mb, (s * .145, -.045, .64), (.072, .065, .14))           # квадрицепс
        blob(mb, (s * .095, 0, .70), (.055, .07, .11))               # внутренняя часть бедра
        blob(mb, (s * .14, -.03, .48), (.062, .058, .06))             # колено
        blob(mb, (s * .145, .025, .34), (.078, .08, .11))             # икра
        limb(mb, (s * .14, -.01, .47), (s * .135, 0, .10), .055, .055)  # голень
        blob(mb, (s * .135, 0, .09), (.045, .05, .06))                # лодыжка


BODY = sculpt("Body", body, mat=M["skin"])

# ---------------------------------------------------------------- руки: отдельные детали, заходят в плечо
J = {s: Vector((s * .315, 0, 1.50)) for s in S}
E = {s: Vector((s * .42, .04, 1.21)) for s in S}
W = {s: Vector((s * .49, 0, .98)) for s in S}
ARMS = {}
for s in S:
    def arm(mb, s=s):
        j, e, w = J[s], E[s], W[s]
        blob(mb, j + Vector((s * .01, .0, -.04)), (.065, .07, .08))              # основа плеча (дельта — отдельно)
        limb(mb, j + (e - j) * .12, e, .075, .08)                                # плечо руки
        blob(mb, j.lerp(e, .55) + Vector((0, -.035, 0)), (.068, .062, .11), e - j)  # бицепс
        blob(mb, j.lerp(e, .45) + Vector((s * .01, .04, 0)), (.068, .068, .12), e - j)  # трицепс
        blob(mb, e, (.055, .055, .05))
        limb(mb, e, w, .072, .064)                                               # предплечье
        blob(mb, e.lerp(w, .22) + Vector((s * .015, -.02, 0)), (.07, .065, .085), w - e)  # толстое у локтя
        blob(mb, w, (.045, .038, .035))
    ARMS[s] = sculpt("Arm" + ("L" if s > 0 else "R"), arm, smooth=14, mat=M["skin"])

DELTS = {}
for s in S:
    def delt(mb, s=s):
        j, e = J[s], E[s]
        blob(mb, j + Vector((s * .012, -.005, .0)), (.07, .085, .092))
        blob(mb, j.lerp(e, .3) + Vector((s * .02, -.01, 0)), (.058, .068, .07), e - j)   # клин к локтю
    DELTS[s] = sculpt("Delt" + ("L" if s > 0 else "R"), delt, mat=M["skin"])

# кисти в белой обмотке: кулак
HANDS = {}
for s in S:
    def hand(mb, s=s):
        w = W[s]; c = w + Vector((s * .008, -.01, -.09))
        blob(mb, w + Vector((0, 0, -.025)), (.048, .04, .04))                  # запястье в обмотке
        blob(mb, c, (.068, .05, .08))                                          # ладонь-кулак, крупный
        for i in range(4):                                                     # костяшки и пальцы
            blob(mb, c + Vector((s * (.036 - i * .024), -.04, -.05 + .007 * abs(i - 1.5))), (.019, .026, .026))
        blob(mb, c + Vector((-s * .045, -.03, .005)), (.02, .022, .042), (s * .2, -.6, -1))  # большой палец
    HANDS[s] = sculpt("Hand" + ("L" if s > 0 else "R"), hand, res=.006, mat=M["wrap"])

# ---------------------------------------------------------------- голова: отдельно, сидит на шее
def head(mb):
    blob(mb, (0, .01, 1.765), (.10, .115, .105))
    blob(mb, (0, -.04, 1.70), (.095, .08, .08))
    blob(mb, (0, -.035, 1.645), (.09, .075, .05))
    blob(mb, (0, -.085, 1.625), (.045, .035, .035))
    blob(mb, (0, -.095, 1.765), (.075, .025, .022))
    blob(mb, (0, -.118, 1.712), (.02, .03, .035), (0, -.4, 1))
    blob(mb, (0, -.13, 1.69), (.022, .022, .02))
    for s in S:
        blob(mb, (s * .06, -.075, 1.69), (.04, .035, .035))
        blob(mb, (s * .1, .01, 1.72), (.02, .036, .05))                                   # большое ухо
        blob(mb, (s * .038, -.105, 1.738), (.022, .02, .016), neg=True, stiff=1.2)  # глазницы


HEAD = sculpt("Head", head, res=.006, mat=M["skin"])


def sph(name, c, r, mat, parent_col=CHAR, seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.location = c; parent_col.objects.link(o)
    return o


def box(name, c, d, mat, bevel=.0, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * d[0], v.co.y * d[1], v.co.z * d[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.location = c; o.rotation_euler = [math.radians(a) for a in rot]; CHAR.objects.link(o)
    return o


FACE = []
for s in S:
    FACE.append(sph("Eye" + str(s), (s * .038, -.098, 1.737), (.018, .014, .015), M["white"]))
    FACE.append(sph("Iris" + str(s), (s * .036, -.111, 1.734), (.0068, .003, .0075), M["iris"]))
    FACE.append(sph("Lid" + str(s), (s * .038, -.1, 1.742), (.021, .018, .0115), M["skin"]))             # тяжёлое верхнее веко
    FACE.append(sph("Brow" + str(s), (s * .042, -.117, 1.766), (.03, .009, .0095), M["brow"]))
    FACE[-1].rotation_euler = (0, math.radians(-s * 9), math.radians(s * 12))
FACE.append(sph("Mouth", (0, -.124, 1.658), (.03, .008, .010), M["mouth"]))
FACE.append(sph("Teeth", (0, -.128, 1.662), (.022, .004, .0045), M["teeth"]))

# борода с усами
def beard(mb):
    blob(mb, (0, -.09, 1.628), (.078, .048, .044), stiff=3)                       # квадратный низ
    for s in S:
        blob(mb, (s * .066, -.05, 1.65), (.036, .062, .056))
        blob(mb, (s * .072, -.075, 1.68), (.03, .038, .032))
        blob(mb, (s * .094, -.012, 1.705), (.016, .032, .042))
        blob(mb, (s * .024, -.124, 1.677), (.031, .013, .011))
    blob(mb, (0, -.127, 1.655), (.032, .02, .016), neg=True, stiff=1.5)                   # место для рта


BEARD = sculpt("Beard", beard, res=.005, smooth=4, mat=M["beard"])

# рыжая площадка: короб со скруглёнными рёбрами + виски
HAIR = []          # см. ниже, после функции shell


# ---------------------------------------------------------------- одежда: копии поверхности тела, отдельные меши
def iso_cut(bm, f):
    """Разрезать меш по линии f=0 (ровный край вместо лесенки из граней)."""
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    val = {v: f(v.co) for v in bm.verts}
    newv = set()
    for e in [e for e in bm.edges if val[e.verts[0]] * val[e.verts[1]] < 0]:
        a_, b_ = e.verts
        t = val[a_] / (val[a_] - val[b_])
        ne, nv = bmesh.utils.edge_split(e, a_, t)
        val[nv] = 0.0; newv.add(nv)
    for fc in list(bm.faces):
        vs = [v for v in fc.verts if v in newv]
        if len(vs) == 2 and not any(e.other_vert(vs[0]) is vs[1] for e in vs[0].link_edges):
            try:
                bmesh.utils.face_split(fc, vs[0], vs[1])
            except Exception:
                pass


def shell(src, name, keep, push, mat, regions=(), solid=.006, deform=None):
    """Отдельный меш одежды: часть поверхности src, где keep(p) > 0; сдвиг наружу push(p) м; толщина solid.
    regions: [(поле, материал)] — части с другим материалом, тоже с ровным краем."""
    me = src.data.copy(); me.name = name
    bm = bmesh.new(); bm.from_mesh(me)
    iso_cut(bm, keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if keep(f.calc_center_median()) < 0], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    me.materials.clear(); me.materials.append(mat)
    for fld, key in regions:
        iso_cut(bm, fld)
        me.materials.append(M[key]); idx = len(me.materials) - 1
        for f in bm.faces:
            if fld(f.calc_center_median()) > 0:
                f.material_index = idx
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * push(v.co)
    if deform:
        deform(bm)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); CHAR.objects.link(o)
    if solid:
        so = o.modifiers.new("Sol", "SOLIDIFY"); so.thickness = solid; so.offset = 1; so.use_even_offset = False
        apply_all(o)
    return o


def smooth01(x):
    x = max(0, min(1, x)); return x * x * (3 - 2 * x)


def tank_f(p):
    x = abs(p.x)
    neck = (1.40 + 12 * x * x) if p.y < 0 else (1.52 + 5 * x * x)               # широкий U-вырез
    inner = max(neck - p.z, x - .108)                                         # ниже выреза или уже на лямке
    arm = .176 + .17 * max(0, 1.64 - p.z) - x                                  # пройма: косо от лямки к подмышке
    return min(p.z - 1.035, inner, max(arm, 1.26 - p.z))


SIDE = lambda p: 1 if p.x > 0 else -1
def hem_z(p):
    return .665 + .065 * smooth01((.10 - abs(p.x)) / .09)               # шаговый шов выше, две штанины


CLOTH = [
    shell(BODY, "Tank", tank_f, lambda p: .007, M["tank"]),
    shell(BODY, "Shorts", lambda p: min(p.z - hem_z(p), 1.045 - p.z), lambda p: .012 + .012 * smooth01((.80 - p.z) / .14), M["shorts"],
          [(lambda p: hem_z(p) + .035 - p.z, "hem")]),
    shell(BODY, "Belt", lambda p: min(p.z - 1.012, 1.118 - p.z), lambda p: .026, M["belt"], solid=.012),
    shell(BODY, "SockL", lambda p: min(.17 - p.z, p.x), lambda p: .006, M["sock"]),
    shell(BODY, "SockR", lambda p: min(.17 - p.z, -p.x), lambda p: .006, M["sock"]),
]
# белая полоса по боку шорт
for sd in S:
    CLOTH.append(shell(BODY, "Stripe" + str(sd), lambda p, sd=sd: min(p.z - .70, .975 - p.z, .016 - abs(p.y - .0), sd * p.x - .05),
                       lambda p: .012 + .012 * smooth01((.80 - p.z) / .14) + .0015, M["hem"], solid=.0065))
for s in S:
    w = W[s]; d = (E[s] - W[s]).normalized()
    CLOTH.append(shell(ARMS[s], "Band" + str(s), lambda p, w=w, d=d: min((p - w).dot(d) - .012, .062 - (p - w).dot(d)), lambda p: .011, M["band"]))
def hairline(p):
    side = smooth01((abs(p.x) - .068) / .02) * smooth01((p.y + .075) / .03)
    back = smooth01((p.y - .02) / .05)
    return min(p.z - (1.818 - .115 * side - .06 * back), 1.84 - p.z)       # короткие виски и затылок под блоком


ZB, ZF, HC = 1.755, 1.935, Vector((0, .02))         # от ZB вверх: прямые стенки, плоский верх на ZF
AX, AY, NP = .106, .112, 4.0                           # периметр площадки: скруглённый прямоугольник


def perim(dx, dy):
    r = math.hypot(dx, dy) or 1e-6
    c, s_ = abs(dx) / r, abs(dy) / r
    return 1 / ((c / AX) ** NP + (s_ / AY) ** NP) ** (1 / NP)


def flattop(bm):
    up = [v for v in bm.verts if v.co.z > ZB]
    zh = max(v.co.z for v in up)
    band = {}
    for v in up:                                       # радиус головы в каждом срезе и направлении
        d = v.co.xy - HC
        k = (round((v.co.z - ZB) / .006), round(math.degrees(math.atan2(d.y, d.x)) / 12))
        band[k] = max(band.get(k, 0), d.length)
    for v in up:
        d = v.co.xy - HC
        k = (round((v.co.z - ZB) / .006), round(math.degrees(math.atan2(d.y, d.x)) / 12))
        ratio = d.length / band[k] if band[k] > 1e-6 else 0
        u = (v.co.z - ZB) / (zh - ZB)
        z = v.co.z + (ZF - zh) * u                        # низ у линии роста почти на месте
        z = z + (ZF - z) * smooth01((u - .72) / .28)     # верх сплющить в площадку
        if d.length > 1e-6:
            v.co.xy = HC + d.normalized() * perim(d.x, d.y) * ratio
        v.co.z = z


# площадка-флэттоп: чистый скруглённый брусок (бевел + сглаживание), без сжатых срезов
tm = bpy.data.meshes.new("HairTop"); bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1)
bmesh.ops.scale(bm, vec=(2 * AX, 2 * AY, ZF - ZB), verts=bm.verts)
bm.to_mesh(tm); bm.free()
top = bpy.data.objects.new("HairTop", tm); CHAR.objects.link(top)
top.location = (HC.x, HC.y, (ZB + ZF) / 2)
bv = top.modifiers.new("Bev", "BEVEL"); bv.width = .03; bv.segments = 5; bv.limit_method = "NONE"
sd = top.modifiers.new("Sub", "SUBSURF"); sd.levels = sd.render_levels = 2
apply_all(top)
for v in top.data.vertices:                       # чуть сужаем кверху и скругляем крышку
    u = v.co.z / (ZF - ZB) + .5                    # координаты локальные, центр бруска в нуле
    k_ = 1 - .05 * (1 - smooth01(u / .4)); v.co.x *= k_ + .05 * u; v.co.y *= k_ + .02 * u
for v in top.data.vertices:                       # стриженый неровный верх
    if v.co.z > (ZF - ZB) * .42:
        v.co.z += .006 * math.sin(v.co.x * 95 + 1.3) * math.cos(v.co.y * 70)
for pl in top.data.polygons: pl.use_smooth = True
top.data.materials.append(M["hair"]); HAIR.append(top)
for h in HAIR: h.visible_shadow = False             # без «ряби» от самозатенения
fy = min(v.co.y for v in BODY.data.vertices if abs(v.co.x) < .02 and abs(v.co.z - 1.065) < .01)
bk = bpy.data.meshes.new("Buckle"); bm = bmesh.new()
NU, NV, RR, rr = 32, 10, .03, .0065                   # пряжка-кольцо «Θ»: тор + перекладина
grid = [[bm.verts.new((math.cos(a) * (RR + rr * math.cos(b)) * 1.15, rr * math.sin(b), math.sin(a) * (RR + rr * math.cos(b))))
         for b in (2 * math.pi * j / NV for j in range(NV))] for a in (2 * math.pi * i / NU for i in range(NU))]
for i in range(NU):
    for j in range(NV):
        bm.faces.new((grid[i][j], grid[(i + 1) % NU][j], grid[(i + 1) % NU][(j + 1) % NV], grid[i][(j + 1) % NV]))
bar = bmesh.ops.create_cube(bm, size=1)["verts"]
for v in bar: v.co = Vector((v.co.x * .07, v.co.y * .011, v.co.z * .011))
bm.to_mesh(bk); bm.free(); bk.materials.append(M["buckle"])
BUCK = bpy.data.objects.new("Buckle", bk); BUCK.location = (0, fy - .036, 1.065); CHAR.objects.link(BUCK)

# кроссовки
SHOES = {}
for s in S:
    def shoe(mb, s=s):
        x = s * .135
        blob(mb, (x, .04, .05), (.062, .07, .05))                  # крупные кроссовки
        blob(mb, (x, -.04, .05), (.068, .08, .05))
        blob(mb, (x, -.13, .038), (.06, .06, .038))
        blob(mb, (x, .0, .09), (.055, .065, .03))
    o = sculpt("Shoe" + str(s), shoe, res=.006, mat=M["shoe"])
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, .004), plane_no=(0, 0, 1), clear_inner=True)
    o.data.materials.append(M["sole"])
    for f in bm.faces:
        if f.calc_center_median().z < .02:
            f.material_index = 1
    bm.to_mesh(o.data); bm.free()
    SHOES[s] = o

# ---------------------------------------------------------------- голова: поднять и укоротить под референс
bpy.context.view_layer.update()
for o in [HEAD, BEARD] + FACE + HAIR:
    mw, mi = o.matrix_world.copy(), o.matrix_world.inverted()
    for v in o.data.vertices:
        p = mw @ v.co
        p.z = 1.69 + (p.z - 1.59) * .82; p.x *= 1.02
        v.co = mi @ p
    o.data.update()


# ---------------------------------------------------------------- поза «идёт на камеру» (как на референсе)
def rot_about(p, piv, axis, ang):
    return piv + Matrix.Rotation(ang, 3, axis) @ (p - piv)


def walk_leg(p):
    """Левая нога (+x) шагает вперёд, правая отведена назад с согнутым коленом."""
    q = p.copy()
    for s_, a_hip, a_knee in ((1, -16, 6), (-1, 12, 22)):
        w = smooth01((s_ * p.x + .02) / .04) * smooth01((.90 - p.z) / .12)
        if w <= 0:
            continue
        hip = Vector((s_ * .13, 0, .82)); knee = Vector((s_ * .14, -.03, .48))
        r = p.copy()
        wk = smooth01((.53 - p.z) / .1)
        if wk > 0:
            r = r.lerp(rot_about(r, knee, "X", math.radians(a_knee)), wk)
        r = rot_about(r, hip, "X", math.radians(a_hip))
        q = q + (r - p) * w
    return q - Vector((0, 0, .03))


def walk_arm(p, s_):
    a = p.copy()
    we = smooth01((E[s_].z + .03 - p.z) / .08)                   # локоть чуть согнут, кулак вперёд-внутрь
    a = a.lerp(rot_about(a, E[s_], "X", math.radians(-14)), we)
    a = rot_about(a, J[s_], "Y", math.radians(s_ * 3))            # руки чуть в стороны, как у качка
    a = rot_about(a, J[s_], "X", math.radians(8 * s_))            # отмашка против ног
    return a - Vector((0, 0, .03))


if POSE == "walk":
    bpy.context.view_layer.update()
    for o in list(CHAR.objects):
        if o.type != "MESH":
            continue
        side = None
        for s_ in S:
            if o in (ARMS[s_], HANDS[s_], DELTS[s_]) or o.name in ("Band" + str(s_), "Chalk" + str(s_)):
                side = s_
        mw, mi = o.matrix_world, o.matrix_world.inverted()
        for v in o.data.vertices:
            p = mw @ v.co
            v.co = mi @ (walk_arm(p, side) if side else walk_leg(p))
        o.data.update()


# одежда и шапка волос почти касаются тела: линии пересечения с телом им не нужны, только свой контур
for o in CLOTH + [BUCK]:
    o.lineart.usage = "NO_INTERSECTION"

# ---------------------------------------------------------------- контуры: Line Art по всей коллекции
gp = bpy.data.grease_pencils.new("Ink")
INK = bpy.data.objects.new("Ink", gp); sc.collection.objects.link(INK)
im = bpy.data.materials.new("InkM"); bpy.data.materials.create_gpencil_data(im)
im.grease_pencil.color = lin("#1A1020")
gp.materials.append(im)
lay = gp.layers.new("Lines")
la = INK.modifiers.new("LineArt", "LINEART")
la.source_type = "COLLECTION"; la.source_collection = CHAR
la.target_layer = lay.name; la.target_material = im
la.use_contour = True; la.use_intersection = True; la.use_crease = False; la.use_material = True
la.use_edge_overlap = False; la.use_loose = False
la.crease_threshold = math.radians(120)
la.radius = .0028
la.use_fuzzy_intersections = True

# ---------------------------------------------------------------- свет, фон, камера
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.3; sun.data.angle = 0; sun.rotation_euler = (math.radians(52), 0, math.radians(28)); sc.collection.objects.link(sun)
wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = lin("#3A4A60"); bg.inputs[1].default_value = .08
lp, bg2, mx = (wd.node_tree.nodes.new(k) for k in ("ShaderNodeLightPath", "ShaderNodeBackground", "ShaderNodeMixShader"))
bg2.inputs[0].default_value = lin("#C9D2DE"); bg2.inputs[1].default_value = 1
L = wd.node_tree.links
L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
L.new(mx.outputs[0], wd.node_tree.nodes["World Output"].inputs[0])
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
try:
    sc.render.engine = "BLENDER_EEVEE"
except TypeError:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.eevee.taa_render_samples = 32 if MODE == "final" else 12
sc.render.image_settings.file_format = "PNG"
pct = 100 if MODE == "final" else 60
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "silach.blend"))


def shot(name, loc, at, lens, res=(900, 1200), rad=None):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    la.radius = rad or (Vector(loc) - Vector(at)).length * .0024
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = pct
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)


if POSE == "walk":
    shot("walk_front.png", (0, -4.0, .7), (0, 0, .98), 55, res=(651, 1209))
    sys.exit(0)
shot("v1_front34.png", (1.5, -4.6, 1.15), (0, 0, 1.0), 50)
shot("v2_back.png", (-1.4, 4.6, 1.2), (0, 0, 1.0), 50)
shot("v3_side.png", (4.8, -.3, 1.1), (0, 0, 1.0), 50)
shot("v4_face34.png", (.45, -1.05, 1.83), (0, -.02, 1.80), 60)
shot("v5_face.png", (0, -1.15, 1.81), (0, 0, 1.80), 60)
shot("v6_torso.png", (.9, -2.1, 1.4), (.05, 0, 1.3), 50)
