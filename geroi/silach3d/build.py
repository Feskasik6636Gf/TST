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
    r.color_ramp.interpolation = "CONSTANT"                       # как в мультике: свет и тень с жёсткой границей
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0, lin(shade)
    e[1].position, e[1].color = .42, lin(light)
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
    sc = n("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = .25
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
    skin=toon("Skin", "#C99A76", "#8C604C"), hair=toon("Hair", "#8E3E26", "#5A2216"), beard=toon("Beard", "#6A2A1A", "#461811"),
    brow=toon("Brow", "#8E3A22", "#5E2318"), white=flat("EyeWhite", "#F7F3EE"), iris=flat("Iris", "#5D7FA6"), pupil=flat("Pupil", "#1A1020"),
    chalk=toon("Chalk", "#E6DCDC", "#ADA0A6"), ink=flat("InkLine", "#4A2A20"), rim=flat("NeckRim", "#E3BC98"),
    mouth=flat("Mouth", "#4A1418"), teeth=flat("Teeth", "#F6F1E6"),
    tank=toon("Tank", "#2B4FB8", "#1A2A6E"), shorts=toon("Shorts", "#2F5FD0", "#1B2F80"), hem=toon("Hem", "#F4F1EA", "#B8B3C6"),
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
    blob(mb, (0, .01, .86), (.175, .115, .12))                       # таз
    blob(mb, (0, -.01, 1.0), (.17, .115, .12))                       # живот ровный
    blob(mb, (0, 0, 1.12), (.19, .125, .12))                         # талия
    blob(mb, (0, 0, 1.29), (.225, .135, .18))                        # грудная клетка-бочка
    blob(mb, (0, -.01, 1.44), (.215, .13, .10))                      # верх груди, плоский
    blob(mb, (0, .06, 1.36), (.20, .08, .17))                        # спина
    blob(mb, (0, .015, 1.645), (.122, .10, .14))                     # толстая шея
    for s in S:
        blob(mb, (s * .09, -.06, 1.39), (.10, .07, .07))             # грудные, без ложбинки
        blob(mb, (s * .165, .03, 1.30), (.07, .09, .15))             # широчайшие
        limb(mb, (s * .08, .05, 1.665), (s * .27, .015, 1.575), .072, .066)  # трапеция: от уха косо к плечу
        blob(mb, (s * .16, .05, 1.595), (.11, .07, .07))
        blob(mb, (s * .25, .01, 1.53), (.075, .085, .07))             # верх плеча под дельту
        blob(mb, (s * .09, .07, .84), (.10, .08, .10))               # ягодицы
        limb(mb, (s * .13, 0, .82), (s * .14, -.01, .48), .098, .105)  # бедро
        blob(mb, (s * .145, -.045, .64), (.072, .065, .14))           # квадрицепс
        blob(mb, (s * .095, 0, .70), (.055, .07, .11))               # внутренняя часть бедра
        blob(mb, (s * .14, -.03, .48), (.062, .058, .06))             # колено
        blob(mb, (s * .145, .025, .34), (.078, .08, .11))             # икра
        limb(mb, (s * .14, -.01, .47), (s * .135, 0, .10), .055, .055)  # голень
        blob(mb, (s * .135, 0, .09), (.045, .05, .06))                # лодыжка


BODY = sculpt("Body", body, mat=M["skin"], voxel=.0045, smooth=30)

# ---------------------------------------------------------------- руки: отдельные детали, заходят в плечо
J = {s: Vector((s * .30, 0, 1.53)) for s in S}
E = {s: Vector((s * .42, .04, 1.21)) for s in S}
W = {s: Vector((s * .49, 0, .98)) for s in S}
ARMS = {}
for s in S:
    def arm(mb, s=s):
        j, e, w = J[s], E[s], W[s]
        blob(mb, j + Vector((s * .015, -.005, 0)), (.115, .11, .12))             # огромная круглая дельта
        limb(mb, j, e, .092, .092)                                               # плечо руки — ровная толстая труба
        blob(mb, e, (.064, .064, .055))
        limb(mb, e, w, .072, .066)                                               # предплечье
        blob(mb, e.lerp(w, .25), (.077, .072, .09), w - e)                       # мощное у локтя
        blob(mb, w, (.05, .042, .035))
    ARMS[s] = sculpt("Arm" + ("L" if s > 0 else "R"), arm, smooth=40, mat=M["skin"], voxel=.004)

DELTS = {s: None for s in S}                                                     # дельта теперь часть руки

# кисти в белой обмотке: кулак
HANDS = {}
for s in S:
    def hand(mb, s=s):
        w = W[s]; c = w + Vector((s * .008, -.005, -.09))
        blob(mb, w + Vector((0, 0, -.025)), (.048, .04, .04))                  # запястье
        blob(mb, c, (.064, .046, .078))                                        # ладонь-кулак
    HANDS[s] = sculpt("Hand" + ("L" if s > 0 else "R"), hand, res=.006, mat=M["chalk"])
    c = W[s] + Vector((s * .008, -.005, -.09))
    for i in range(4):                                                         # 4 согнутых пальца спереди
        fx = s * (.039 - i * .026)
        def finger(mb, fx=fx, i=i):
            top = c + Vector((fx, -.04, .02 - .006 * abs(i - 1.5)))
            bot = c + Vector((fx, -.03, -.06 + .006 * abs(i - 1.5)))
            limb(mb, top, bot, .0135, .016)
            blob(mb, bot + Vector((0, .012, -.004)), (.0135, .018, .014))      # костяшка снизу
        sculpt("F%d_%d" % (s, i), finger, res=.003, smooth=3, mat=M["chalk"])
    def thumb(mb):
        limb(mb, c + Vector((-s * .05, -.01, .03)), c + Vector((-s * .03, -.05, -.005)), .016, .017)
    sculpt("F%d_t" % s, thumb, res=.003, smooth=3, mat=M["chalk"])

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


# рыжая площадка: короб со скруглёнными рёбрами + виски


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
    for f in bm.faces:
        f.material_index = 0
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
    neck = (1.37 + .25 * (1 - max(0, 1 - (x / .116) ** 3) ** (1 / 3))) if p.y < 0 else (1.52 + 5 * x * x)               # глубокий широкий U-вырез
    inner = max(neck - p.z, x - .112)                                         # ниже выреза или уже на лямке
    arm = .16 + .19 * max(0, 1.66 - p.z) - x                                  # пройма: косо от лямки к подмышке
    return min(p.z - 1.035, inner, max(arm, 1.26 - p.z))


SIDE = lambda p: 1 if p.x > 0 else -1
def paint(ob, field, key):
    """Нарисовать зону цветом прямо на поверхности (ровный край, линия Line Art по границе материала)."""
    me = ob.data
    if M[key].name not in me.materials:
        me.materials.append(M[key])
    idx = list(me.materials).index(M[key])
    bm = bmesh.new(); bm.from_mesh(me)
    iso_cut(bm, field)
    for f in bm.faces:
        if field(f.calc_center_median()) > 0:
            f.material_index = idx
    bm.to_mesh(me); bm.free()
    for pl in me.polygons:
        pl.use_smooth = True


paint(BODY, tank_f, "tank")


def hem_z(p):
    return .665 + .065 * smooth01((.10 - abs(p.x)) / .09)               # шаговый шов выше, две штанины


CLOTH = [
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

# ---------------------------------------------------------------- голова: один блок, всё лицо нарисовано на нём
HX, HY, HZ0, HZ1 = .11, .12, 1.66, 1.96            # полуширина, полуглубина, низ бороды, верх флэттопа


def sgnpow(c, m):
    return math.copysign(abs(c) ** m, c)


hm = bpy.data.meshes.new("Head"); bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=160, v_segments=120, radius=1)
zc, hc = (HZ0 + HZ1) / 2, (HZ1 - HZ0) / 2
for v in bm.verts:
    d = v.co.normalized(); lat = math.asin(max(-1, min(1, d.z))); lon = math.atan2(d.y, d.x)
    x = HX * sgnpow(math.cos(lat), .22) * sgnpow(math.cos(lon), .55)
    y = HY * sgnpow(math.cos(lat), .22) * sgnpow(math.sin(lon), .55)
    z = zc + hc * sgnpow(math.sin(lat), .22)
    if y < 0:
        y -= .012 * smooth01((1.76 - z) / .07)                     # борода-подбородок чуть вперёд
        y += .014 * smooth01((z - 1.87) / .08)                     # лоб слегка назад
    else:
        y *= 1 - .18 * smooth01((1.74 - z) / .08)                 # затылок уходит в шею
    x *= 1 - .08 * smooth01((1.72 - z) / .06)                     # скругление низа челюсти
    if z > HZ1 - .012:                                            # стриженый неровный верх
        z += .006 * math.sin(x * 95 + 1.3) * math.cos(y * 70)
    v.co = Vector((x, y, z))
bm.to_mesh(hm); bm.free()
HEAD = bpy.data.objects.new("Head", hm); CHAR.objects.link(HEAD); hm.materials.append(M["skin"])
rm = HEAD.modifiers.new("R", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = .0032   # ровная мелкая сетка под рисунок
sm = HEAD.modifiers.new("S", "SMOOTH"); sm.factor = .5; sm.iterations = 3
apply_all(HEAD)

FRONT = lambda p: -.05 - p.y                                       # только лицевая сторона


def hair_f(p):
    x = abs(p.x)
    h = 1.90 - .05 * smooth01((x - .06) / .035)                   # линия роста: прямая, углы скруглены
    sw = smooth01((p.y + .075) / .04); h = h * (1 - sw) + 1.835 * sw   # бока: до верха уха
    bw = smooth01((p.y - .01) / .05); h = h * (1 - bw) + 1.70 * bw     # затылок целиком
    return p.z - h


def beard_f(p):
    x = abs(p.x)
    if x < .035:
        top = 1.768                                                  # усы под носом
    elif x < .068:
        top = 1.768 - .036 * smooth01((x - .035) / .033)              # концы усов вниз к уголкам рта
    else:
        top = 1.732 + .062 * smooth01((x - .068) / .04)               # край бороды по щеке вверх к уху
    sw = smooth01((p.y + .065) / .04); top = top * (1 - sw) + 1.84 * sw  # бакенбарды до волос
    return min(top - p.z, .02 - p.y)


def mouth_c(x):
    return 1.736 + 5 * x * x                                       # линия улыбки


def mouth_f(p):
    return min(FRONT(p), 1 - (p.x / .04) ** 2 - ((p.z - mouth_c(p.x) + .004) / .016) ** 2)


def teeth_f(p):
    return min(mouth_f(p), p.z - mouth_c(p.x) + .001)


def eye_f(p, s, r):
    cx, cz = s * .043, 1.833
    return min(FRONT(p), 1 - ((p.x - cx) / r[0]) ** 2 - ((p.z - cz + .004 * s * (p.x - cx) / .024) / r[1]) ** 2)


def brow_f(p, s):
    dx, dz = p.x - s * .046, p.z - 1.852
    t = math.radians(s * 4); u = dx * math.cos(t) + dz * math.sin(t); w = -dx * math.sin(t) + dz * math.cos(t)
    return min(FRONT(p), 1 - (abs(u) / .031) ** 4 - (abs(w) / .0075) ** 4)


paint(HEAD, hair_f, "hair")
paint(HEAD, beard_f, "beard")
paint(HEAD, mouth_f, "mouth")
paint(HEAD, teeth_f, "teeth")
for s in S:
    paint(HEAD, lambda p, s=s: min(eye_f(p, s, (.026, .012)), p.z - 1.833), "ink")        # тёмное верхнее веко
    paint(HEAD, lambda p, s=s: eye_f(p, s, (.023, .0092)), "white")
    paint(HEAD, lambda p, s=s: min(FRONT(p), .0078 ** 2 - (p.x - s * .041) ** 2 - (p.z - 1.832) ** 2), "iris")
    paint(HEAD, lambda p, s=s: min(FRONT(p), .0034 ** 2 - (p.x - s * .041) ** 2 - (p.z - 1.832) ** 2), "pupil")
    paint(HEAD, lambda p, s=s: brow_f(p, s), "brow")


def nose(mb):
    blob(mb, (0, -.113, 1.805), (.009, .01, .026), (0, -.3, 1))      # спинка
    blob(mb, (0, -.122, 1.781), (.015, .013, .012))                # кончик, широкий
    for s in S:
        blob(mb, (s * .014, -.114, 1.776), (.01, .01, .008))         # крылья


NOSE = sculpt("Nose", nose, res=.003, smooth=3, mat=M["skin"])
EARS = []
for s in S:
    def ear(mb, s=s):
        blob(mb, (s * .12, .006, 1.805), (.024, .036, .05))
        blob(mb, (s * .136, .006, 1.805), (.006, .014, .024), neg=True, stiff=1.5)   # впадина уха
    EARS.append(sculpt("Ear" + str(s), ear, res=.003, smooth=3, mat=M["skin"]))
def seg_f(p, a, b, w):
    """Тонкая нарисованная линия: полоса ширины w вдоль отрезка a-b (в проекции спереди)."""
    a, b = Vector(a), Vector(b); q = Vector((p.x, p.z))
    t = max(0, min(1, (q - a).dot(b - a) / (b - a).length_squared))
    return w - (q - (a + (b - a) * t)).length


LINES = []
for s in S:
    LINES += [((s * .03, 1.505), (s * .16, 1.522), .0028),             # ключицы
              ((s * .088, 1.70), (s * .025, 1.56), .0024)]             # кивательные мышцы — буква V
LINES.append(((0, 1.30), (0, 1.43), .0026))                               # грудина
for a_, b_, w_ in LINES:
    paint(BODY, lambda p, a_=a_, b_=b_, w_=w_: min(-p.y - .02, -tank_f(p), seg_f(p, a_, b_, w_)), "ink")
paint(HEAD, lambda p: min(FRONT(p), seg_f(p, (-.04, 1.877), (.04, 1.877), .0016)), "ink")   # морщина на лбу
for s in S:                                                          # линия низа дельты спереди
    c = J[s] + Vector((s * .015, -.005, 0))
    paint(ARMS[s], lambda p, c=c: min(.025 - abs(((p - c) / .1).length - 1.02) * 4, -p.y + .03, c.z - .035 - p.z), "ink")
for s in S:                                                          # мел на предплечьях
    w = W[s]; d = (E[s] - W[s]).normalized()
    paint(ARMS[s], lambda p, w=w, d=d: .09 - (p - w).dot(d), "chalk")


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

# ---------------------------------------------------------------- голова крупнее (как на крупных планах)
bpy.context.view_layer.update()
HB = Vector((0, .01, 1.66))
for o in [HEAD, NOSE] + EARS:
    mw, mi = o.matrix_world.copy(), o.matrix_world.inverted()
    for v in o.data.vertices:
        v.co = mi @ (HB + (mw @ v.co - HB) * 1.12)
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
            if o in (ARMS[s_], HANDS[s_], DELTS[s_]) or o.name in ("Band" + str(s_), "Chalk" + str(s_)) or o.name.startswith("F%d_" % s_):
                side = s_
        mw, mi = o.matrix_world, o.matrix_world.inverted()
        for v in o.data.vertices:
            p = mw @ v.co
            v.co = mi @ (walk_arm(p, side) if side else walk_leg(p))
        o.data.update()


# одежда и шапка волос почти касаются тела: линии пересечения с телом им не нужны, только свой контур
for o in CLOTH + [BUCK]:
    o.lineart.usage = "NO_INTERSECTION"

for o in CHAR.objects:
    if o.type == "MESH":
        o.visible_shadow = o.name in ("Head", "Nose")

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
shot("v6_bust.png", (0, -1.75, 1.55), (0, 0, 1.52), 50)
