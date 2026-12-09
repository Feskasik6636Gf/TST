"""Плоские рисованные герои в объёмном мире. Работает внутри Blender, запускает flat3d.py.
Мир: X вправо, Y вглубь от камеры, Z вверх, метры. Время в секундах. Полный список функций: references/api.md"""
import bpy, bmesh, json, math, os, random, sys, time
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
OUT, DIR, MODE, WHAT = A[:4]
with open(os.path.join(DIR, "video.json"), encoding="utf-8-sig") as fh:
    CFG = json.load(fh)
with open(os.path.join(OUT, "voice.json"), encoding="utf-8") as fh:
    VOICE = json.load(fh)                           # dur, words [[слово, начало, конец]], env (громкость по кадрам)
FPS, DUR = 30, VOICE["dur"]
END = round(DUR * FPS)
TALL = CFG.get("format", "9:16") == "9:16"
INK = "#2A1B22"
CHECKS, SFX, THINGS, ACTORS, CAM = [], [], [], [], []

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene


# ================= мелочи =================
def clamp(x, a=0., b=1.):
    return max(a, min(b, x))


def lin(x, a=1.):
    return tuple(((int(x[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (a,)


def mixhex(a, b, k):
    return "#" + "".join("%02X" % round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (1, 3, 5))


def dark(c, k=.34):
    """Тень того же цвета: темнее и чуть холоднее."""
    return mixhex(c, "#2B2350", k)


def light(c, k=.3):
    return mixhex(c, "#FFFFFF", k)


EASE = {
    "linear": lambda u: u, "smooth": lambda u: u * u * (3 - 2 * u), "in": lambda u: u ** 2.4, "out": lambda u: 1 - (1 - u) ** 2.6,
    "back": lambda u: 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2,
    "bounce": lambda u: 1 - abs(math.cos(u * math.pi * 2.5)) * (1 - u) ** 1.6,
}


class Track:
    """Значение во времени: с момента t плавно идёт к v за dur секунд."""
    def __init__(self, v):
        self.v0, self.k = v, []

    def to(self, t, v, dur=.4, ease="smooth"):
        self.k.append((t, v, max(dur, 1e-4), EASE[ease])); self.k.sort(key=lambda x: x[0])

    def __call__(self, t):
        c = self.v0
        for t0, v, d, e in self.k:
            if t < t0:
                break
            u = e(clamp((t - t0) / d))
            c = v if u == 1 else tuple(a + (b - a) * u for a, b in zip(c, v)) if isinstance(v, tuple) else c + (v - c) * u
        return c


def step_at(keys, t, d=None):
    """Последнее значение, назначенное не позже t (мгновенная смена)."""
    for k, v in keys:
        if k <= t + 1e-6:
            d = v
    return d


def W(word, n=1, end=False):
    """Секунда, когда в озвучке звучит слово (n-е по счёту)."""
    norm = lambda s: "".join(c for c in s.lower() if c.isalnum())
    hit = [w for w in VOICE["words"] if norm(w[0]) == norm(word)]
    if len(hit) < n:
        raise SystemExit(f"Нет слова «{word}» №{n} в озвучке. Слова: " + " ".join(w[0] for w in VOICE["words"]))
    return hit[n - 1][2 if end else 1]


def sfx(t, name, gain=1.):
    """Звук: pop thud whoosh step ding knock creak splash."""
    SFX.append([round(t, 3), name, gain])


# ================= материалы =================
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree


def node(t, kind, **kw):
    n = t.nodes.new(kind)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def put(t, sock, v):
    if hasattr(v, "is_output"):
        t.links.new(v, sock)
    elif isinstance(v, str):
        sock.default_value = lin(v)
    else:
        sock.default_value = v


def mixc(t, f, a, b, blend="MIX"):
    x = node(t, "ShaderNodeMix", data_type="RGBA", blend_type=blend)
    put(t, x.inputs[0], f); put(t, x.inputs[6], a); put(t, x.inputs[7], b)
    return x.outputs[2]


def math_(t, op, a, b=0., c=None):
    x = node(t, "ShaderNodeMath", operation=op)
    put(t, x.inputs[0], a); put(t, x.inputs[1], b)
    if c is not None:
        put(t, x.inputs[2], c)
    return x.outputs[0]


# Общая группа: оттенок времени суток и дымка вдали. Одна на весь мир.
MG = bpy.data.node_groups.new("Mood", "ShaderNodeTree")
MG.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor")
MG.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
_i, _o = MG.nodes.new("NodeGroupInput"), MG.nodes.new("NodeGroupOutput")
TINT, HAZE, HAMT = node(MG, "ShaderNodeRGB"), node(MG, "ShaderNodeRGB"), node(MG, "ShaderNodeValue")
_c = node(MG, "ShaderNodeCameraData")
_f = math_(MG, "MULTIPLY", math_(MG, "SUBTRACT", 1., math_(MG, "EXPONENT", math_(MG, "MULTIPLY", math_(MG, "MAXIMUM", math_(MG, "SUBTRACT", _c.outputs["View Distance"], 16.), 0.), -.011))), HAMT.outputs[0])
_e = node(MG, "ShaderNodeEmission")
MG.links.new(mixc(MG, _f, mixc(MG, 1., _i.outputs[0], TINT.outputs[0], "MULTIPLY"), HAZE.outputs[0]), _e.inputs[0])
MG.links.new(_e.outputs[0], _o.inputs[0])


def finish_mat(m, t, col):
    g, o = node(t, "ShaderNodeGroup", node_tree=MG), node(t, "ShaderNodeOutputMaterial")
    put(t, g.inputs[0], col); t.links.new(g.outputs[0], o.inputs[0])
    return m


def cut_mat():
    """Бумажные герои: цвет в вершинах, тень полумесяцем или полосой, светлый край."""
    m, t = new_mat("Cut")
    c, s, q = [node(t, "ShaderNodeAttribute", attribute_name=n) for n in ("col", "shc", "q")]
    x = node(t, "ShaderNodeSeparateXYZ"); t.links.new(q.outputs["Vector"], x.inputs[0])
    u, v, k = x.outputs
    d = lambda a, b: math_(t, "SQRT", math_(t, "ADD", math_(t, "POWER", math_(t, "ABSOLUTE", math_(t, "ADD", u, a)), 2.), math_(t, "POWER", math_(t, "ABSOLUTE", math_(t, "ADD", v, b)), 2.)))
    moon = math_(t, "MULTIPLY", math_(t, "GREATER_THAN", d(.17, -.15), 1.), math_(t, "COMPARE", k, 1., .1))
    band = math_(t, "MULTIPLY", math_(t, "GREATER_THAN", math_(t, "SUBTRACT", math_(t, "MULTIPLY", u, .85), math_(t, "MULTIPLY", v, .22)), .52), math_(t, "COMPARE", k, 2., .1))
    rim = math_(t, "MULTIPLY", math_(t, "GREATER_THAN", d(-.07, .06), 1.0), math_(t, "COMPARE", k, 1., .1))
    col = mixc(t, math_(t, "MULTIPLY", rim, .45), c.outputs["Color"], (1, 1, 1, 1))
    col = mixc(t, math_(t, "MAXIMUM", moon, band), col, s.outputs["Color"])
    return finish_mat(m, t, col)


def line_mat():
    m, t = new_mat("Line")
    g, tr, x, o = [node(t, k) for k in ("ShaderNodeNewGeometry", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial")]
    e = node(t, "ShaderNodeGroup", node_tree=MG); put(t, e.inputs[0], INK)
    t.links.new(g.outputs["Backfacing"], x.inputs[0]); t.links.new(tr.outputs[0], x.inputs[1]); t.links.new(e.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0])
    return m


CUT, LINE, MATS = cut_mat(), line_mat(), {}


def surf(base, pattern=None, scale=1., axis="xy", second=None, gap=None):
    """Объёмная поверхность. pattern: None, tiles, bricks, planks, grass, wood, water. axis: плоскость рисунка (xy пол, xz стена, yz боковая)."""
    key = (base, pattern, scale, axis, second, gap)
    if key in MATS:
        return MATS[key]
    m, t = new_mat("Surf")
    d, s, r = node(t, "ShaderNodeBsdfDiffuse"), node(t, "ShaderNodeShaderToRGB"), node(t, "ShaderNodeValToRGB")
    d.inputs[0].default_value = (1, 1, 1, 1)
    r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = .16
    t.links.new(d.outputs[0], s.inputs[0]); t.links.new(s.outputs[0], r.inputs[0])
    tc, sp, co = node(t, "ShaderNodeTexCoord"), node(t, "ShaderNodeSeparateXYZ"), node(t, "ShaderNodeCombineXYZ")
    t.links.new(tc.outputs["Object"], sp.inputs[0])
    for i, a in enumerate(axis):
        t.links.new(sp.outputs["xyz".index(a)], co.inputs[i])
    P, second = co.outputs[0], second or mixhex(base, "#FFF2D8", .28)
    if pattern in ("tiles", "bricks", "planks"):
        b = node(t, "ShaderNodeTexBrick")
        w, h, mo = {"tiles": (1.1, .62, .018), "bricks": (.52, .22, .012), "planks": (2.6, .24, .010)}[pattern]
        b.offset = .37 if pattern == "planks" else .5
        for k, v in (("Vector", P), ("Color1", base), ("Color2", second), ("Mortar", gap or dark(base, .55)), ("Scale", 1 / scale), ("Mortar Size", mo), ("Mortar Smooth", 0.), ("Bias", 0.), ("Brick Width", w), ("Row Height", h)):
            put(t, b.inputs[k], v)
        col = b.outputs["Color"]
    elif pattern:
        n = node(t, "ShaderNodeTexNoise", noise_dimensions="4D")
        mp = node(t, "ShaderNodeMapping"); t.links.new(P, mp.inputs[0])
        mp.inputs["Scale"].default_value = {"grass": (.5, 1.2, 1), "wood": (.8, 9, 1), "water": (.35, 2.6, 1)}[pattern]
        c2 = node(t, "ShaderNodeValToRGB"); c2.color_ramp.interpolation = "CONSTANT"; e = c2.color_ramp.elements
        e[1].position = .54; q = e.new(.63)
        e[0].color, e[1].color, q.color = lin(base), lin(mixhex(base, second, .55)), lin(second)
        t.links.new(mp.outputs[0], n.inputs["Vector"]); n.inputs["Scale"].default_value = 1.3 / scale; n.inputs["Detail"].default_value = 1. if pattern == "wood" else 3.
        t.links.new(n.outputs[0], c2.inputs[0]); col = c2.outputs[0]
        if pattern == "water":
            for f, v in ((1, 0.), (END, DUR * .45)):
                n.inputs["W"].default_value = v; n.inputs["W"].keyframe_insert("default_value", frame=f)
    else:
        col = node(t, "ShaderNodeRGB").outputs[0]; col.default_value = lin(base)
    n2 = node(t, "ShaderNodeTexNoise"); t.links.new(tc.outputs["Object"], n2.inputs["Vector"]); n2.inputs["Scale"].default_value = 1.1     # мягкие пятна краски
    blot = node(t, "ShaderNodeMapRange"); t.links.new(n2.outputs[0], blot.inputs[0])
    for k, v in (("From Min", .3), ("From Max", .7), ("To Min", .86), ("To Max", 1.08)):
        blot.inputs[k].default_value = v
    col = mixc(t, 1., col, blot.outputs[0], "MULTIPLY")
    MATS[key] = finish_mat(m, t, mixc(t, r.outputs[0], mixc(t, 1., col, (.40, .36, .58, 1), "MULTIPLY"), col))
    return MATS[key]


# ================= перо: рисует плоские фигуры =================
def smooth(pts, closed=True, n=6):
    """Скруглить ломаную."""
    r, L = [], len(pts)
    g = (lambda i: pts[i % L]) if closed else (lambda i: pts[clamp(i, 0, L - 1)])
    for i in range(L if closed else L - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(n):
            u = j / n
            r.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u ** 3) for k in (0, 1)))
    if not closed:
        r.append(tuple(pts[-1]))
    return r


def oval(x, z, rx, rz=None, a0=0, a1=360, n=40):
    rz = rx if rz is None else rz
    k = n if a1 - a0 >= 360 else n + 1
    return [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), z + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(k)]


def rect(x, z, w, h, r=0.):
    """Прямоугольник с центром x,z и скруглением r."""
    if r <= 0:
        return [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)]
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    return sum((oval(x + sx * (w / 2 - r), z + sz * (h / 2 - r), r, r, a, a + 90, 6) for sx, sz, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180))), [])


def grow(p, w):
    """Раздвинуть контур фигуры наружу на w."""
    q = [a for i, a in enumerate(p) if math.dist(a, p[i - 1]) > 1e-5]
    s = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))
    sg, r = (1 if s > 0 else -1), []
    for i, c in enumerate(q):
        a, b = q[i - 1], q[(i + 1) % len(q)]
        e1, e2 = (c[0] - a[0], c[1] - a[1]), (b[0] - c[0], b[1] - c[1])
        l1, l2 = math.hypot(*e1), math.hypot(*e2)
        n1, n2 = (e1[1] / l1, -e1[0] / l1), (e2[1] / l2, -e2[0] / l2)
        m = (n1[0] + n2[0], n1[1] + n2[1]); k = max(m[0] ** 2 + m[1] ** 2, .7)
        r.append((c[0] + sg * 2 * w * m[0] / k, c[1] + sg * 2 * w * m[1] / k))
    return r


def far_gap(y):
    """Зазор между слоями рисунка: вдали больше, иначе слои мерцают."""
    return max(.0025, y * .0005)


class Pen:
    def __init__(self, gap=.0025):
        self.v, self.f, self.c, self.s, self.q, self.layer, self.gap, self.st = [], [], [], [], [], 0, gap, [Matrix.Identity(3)]

    def push(self, x=0, z=0, rot=0, sx=1, sz=None):
        """Сдвиг, поворот в градусах, масштаб. Закрывать pop()."""
        a = math.radians(rot); sz = sx if sz is None else sz
        self.st.append(self.st[-1] @ Matrix(((math.cos(a) * sx, -math.sin(a) * sz, x), (math.sin(a) * sx, math.cos(a) * sz, z), (0, 0, 1))))

    def pop(self):
        self.st.pop()

    def at(self, x, z):
        p = self.st[-1] @ Vector((x, z, 1))
        return p.x, p.y

    def _add(self, pts, col, sh, mode):
        p = [self.at(*a) for a in pts]
        x0, x1, z0, z1 = min(a[0] for a in p), max(a[0] for a in p), min(a[1] for a in p), max(a[1] for a in p)
        cx, cz, w, h = (x0 + x1) / 2, (z0 + z1) / 2, max(1e-6, (x1 - x0) / 2), max(1e-6, (z1 - z0) / 2)
        n = len(self.v); self.layer += 1
        self.v += [(a[0], -self.layer * self.gap, a[1]) for a in p]
        self.f.append(tuple(range(n, n + len(p))))
        self.c += [col] * len(p); self.s += [sh] * len(p); self.q += [((a[0] - cx) / w, (a[1] - cz) / h, mode) for a in p]

    def shape(self, pts, fill, line=.013, shade=None, form="band"):
        """Фигура с контуром. form: band (тень полосой справа), ball (полумесяц для круглого), flat (без тени)."""
        if line:
            self._add(grow(pts, line), lin(INK), lin(INK), 0)
        self._add(pts, lin(fill), lin(shade or dark(fill)), {"flat": 0, "ball": 1, "band": 2}[form])

    def line(self, pts, w=.02, color=INK, taper=0.):
        """Линия толщиной w с круглыми концами, taper сужает конец."""
        pts = [a for i, a in enumerate(pts) if i == 0 or math.dist(a, pts[i - 1]) > 1e-5]
        if len(pts) < 2:
            return self._add(oval(*pts[0], w / 2, n=12), lin(color), lin(color), 0)
        L, R, n = [], [], len(pts)
        for i, c in enumerate(pts):
            a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
            d = math.atan2(b[1] - a[1], b[0] - a[0]); h = w / 2 * (1 - taper * i / (n - 1))
            L.append((c[0] - math.sin(d) * h, c[1] + math.cos(d) * h)); R.append((c[0] + math.sin(d) * h, c[1] - math.cos(d) * h))
            if i == 0:
                cap0 = [(c[0] + h * math.cos(d + k * math.pi / 6), c[1] + h * math.sin(d + k * math.pi / 6)) for k in range(4, 9)]
            if i == n - 1:
                cap1 = [(c[0] + h * math.cos(d + k * math.pi / 6), c[1] + h * math.sin(d + k * math.pi / 6)) for k in range(-2, 3)]
        self._add(R + cap1 + L[::-1] + cap0, lin(color), lin(color), 0)

    def fill(self, me):
        me.clear_geometry()
        me.from_pydata(self.v, [], self.f)
        for n, ty, d, k in (("col", "FLOAT_COLOR", self.c, "color"), ("shc", "FLOAT_COLOR", self.s, "color"), ("q", "FLOAT_VECTOR", self.q, "vector")):
            me.attributes.new(n, ty, "POINT").data.foreach_set(k, [x for a in d for x in a])
        if not me.materials:
            me.materials.append(CUT)


# ================= предметы =================
class Thing:
    """Любой предмет: двигается, крутится, появляется."""
    def __init__(self, obj, draw=None, face_cam=False):
        self.o, self.draw, self.face_cam = obj, draw, face_cam
        self.p, self.r, self.s, self.vis = Track(tuple(obj.location)), Track(tuple(math.degrees(a) for a in obj.rotation_euler)), Track(1.), []
        THINGS.append(self)

    def move(self, t, x=None, y=None, z=None, dur=.5, ease="smooth"):
        c = self.p(t); self.p.to(t, tuple(float(c[i] if v is None else v) for i, v in enumerate((x, y, z))), dur, ease); return self

    def turn(self, t, rx=None, ry=None, rz=None, dur=.5, ease="smooth"):
        """Повернуть в градусах. ry крутит в плоскости кадра."""
        c = self.r(t); self.r.to(t, tuple(float(c[i] if v is None else v) for i, v in enumerate((rx, ry, rz))), dur, ease); return self

    def size(self, t, k, dur=.3, ease="back"):
        self.s.to(t, float(k), dur, ease); return self

    def pop(self, t, dur=.28, sound="pop"):
        """Появиться с пружинкой в момент t."""
        self.vis += [(-9, False), (t, True)]; self.s.v0 = .02; self.s.to(t, 1., dur, "back")
        if sound:
            sfx(t, sound, .5)
        return self

    def show(self, t, on=True):
        if not self.vis:
            self.vis.append((-9, not on))
        self.vis.append((t, on)); self.vis.sort(key=lambda x: x[0]); return self

    def apply(self, t, yaw):
        on = step_at(self.vis, t, True)
        for o in [self.o, *self.o.children_recursive]:
            o.hide_render = not on
        if not on:
            return
        self.o.location = self.p(t); k = max(1e-3, self.s(t)); self.o.scale = (k, k, k)
        r = [math.radians(a) for a in self.r(t)]
        self.o.rotation_euler = (r[0], r[1], r[2] + (yaw if self.face_cam else 0))
        if self.draw:
            pen = Pen(far_gap(self.o.location.y)); self.draw(pen, t); pen.fill(self.o.data) if pen.v else self.o.data.clear_geometry()


def link(name, me, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); o.location = loc; sc.collection.objects.link(o)
    return o


def solid(bm, mat, loc, line, name="Solid", soft=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    if soft:
        for p in me.polygons:
            p.use_smooth = True
    o = link(name, me, loc)
    if line:
        k = link(name + "_line", me.copy()); k.data.materials.clear(); k.data.materials.append(LINE); k.parent = o; k.visible_shadow = False
        d = k.modifiers.new("L", "DISPLACE"); d.strength = line; d.mid_level = 0
    return Thing(o)


def box(x, y, z, w, d, h, mat="#B98552", line=.014, bevel=.012):
    """Коробка: x,y центр, z НИЗ, ширина, глубина, высота. mat: цвет или surf(...)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * d, v.co.z * h))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, w / 4, d / 4, h / 4), segments=1, affect="EDGES")
    return solid(bm, surf(mat) if isinstance(mat, str) else mat, (x, y, z + h / 2), line)


def prism(pts, y, depth, mat="#B98552", x=0, z=0, line=.014):
    """Фигура из точек (x,z), вытянутая в глубину: корпус, крыша, утёс."""
    bm = bmesh.new()
    a, b = [[bm.verts.new((p[0], s * depth / 2, p[1])) for p in pts] for s in (-1, 1)]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((a[j], a[i], b[i], b[j]))
    return solid(bm, surf(mat) if isinstance(mat, str) else mat, (x, y, z), line)


def cyl(x, y, z, r, h, mat="#B98552", r2=None, line=.012, n=28):
    """Цилиндр или конус (r2 радиус сверху), z НИЗ."""
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else max(r2, .001), depth=h)
    return solid(bm, surf(mat) if isinstance(mat, str) else mat, (x, y, z + h / 2), line)


def barrel(x, y, z=0, r=.24, h=.62, mat="#B5793F"):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=h)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > h * .9], cuts=5)
    for v in bm.verts:
        k = 1 + .2 * (1 - (v.co.z / (h / 2)) ** 2); v.co.x *= k; v.co.y *= k
    t = solid(bm, surf(mat, "wood", .3, "zx", dark(mat, .25)), (x, y, z + h / 2), .012)
    for k in (-.30, .30):
        c = cyl(0, 0, 0, r * 1.155, .05, "#6F7588", line=.008); THINGS.remove(c); c.o.parent = t.o; c.o.location = (0, 0, k * h)
    return t


def crate(x, y, z=0, s=.6, color="#B98552"):
    """Деревянный ящик с рамой."""
    t = box(x, y, z, s, s, s, color); k = s * .13

    def d(p):
        for q in (-.17, .17):
            p.line([(-s * .48, s * (.5 + q)), (s * .48, s * (.5 + q))], .010, dark(color, .5))
        p.shape([(-s * .42, s * .10), (-s * .30, s * .06), (s * .42, s * .90), (s * .30, s * .94)], light(color, .10), .009, form="flat")
        for a, b, w, h in ((0, s - k / 2, s, k), (0, k / 2, s, k), (-s / 2 + k / 2, s / 2, k, s), (s / 2 - k / 2, s / 2, k, s)):
            p.shape(rect(a, b, w, h), light(color, .16), .009, form="flat")
    f = flat(d); THINGS.remove(f); f.o.parent = t.o; f.o.location = (0, -s / 2 - .012, -s / 2)
    return t


def flat(draw, x=0, y=0, z=0, live=False, face_cam=False, shadow=False):
    """Плоская картинка: draw(pen) рисует один раз, live=True: draw(pen, t) рисует каждый кадр. z=0 внизу рисунка."""
    me = bpy.data.meshes.new("Flat"); o = link("Flat", me, (x, y, z)); o.visible_shadow = shadow
    if not live:
        pen = Pen(far_gap(y)); draw(pen); pen.fill(me)
    return Thing(o, draw if live else None, face_cam)


def font():
    for p in (CFG.get("font_file"), r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf"):
        if p and os.path.exists(p if os.path.isabs(p) else os.path.join(DIR, p)):
            return bpy.data.fonts.load(p if os.path.isabs(p) else os.path.join(DIR, p), check_existing=True)


def text(s, x, y, z, size=.3, color="#FFFFFF", back=None):
    """Надпись в мире, центр в x,z. Можно менять: set_text(вещь, t, новый текст)."""
    c = bpy.data.curves.new("Text", "FONT"); c.body = s; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"
    f = font()
    if f:
        c.font = f
    m, t = new_mat("TextM"); c.materials.append(finish_mat(m, t, color))
    o = link("Text", c, (x, y, z)); o.rotation_euler = (math.pi / 2, 0, 0); o.visible_shadow = False
    th = Thing(o); th.words = [(-9, s)]
    return th


def set_text(th, t, s):
    th.words.append((t, s)); th.words.sort(key=lambda k: k[0])


def sign(s, x, y, z=0, w=1.5, h=.75, post=.8, color="#A86B3A", ink="#FFF6E0", size=None):
    """Деревянная табличка на двух ножках. Возвращает (доска, надпись)."""
    for k in (-1, 1):
        box(x + k * w * .38, y + .04, z, .09, .09, post + h * .95, dark(color, .25))
    b = box(x, y, z + post, w, .08, h, surf(color, "planks", 1., "xz", light(color, .12)))
    return b, text(s, x, y - .07, z + post + h / 2, size or min(h * .5, w / max(1, len(s)) * 1.35), ink)


def glow(x, y, z, r=1., color="#FFB347", power=1., flicker=.06):
    """Светящееся пятно: огонь, свеча, окно, солнце."""
    m, t = new_mat("Glow"); m.surface_render_method = "BLENDED"
    tc, g = node(t, "ShaderNodeTexCoord"), node(t, "ShaderNodeTexGradient", gradient_type="SPHERICAL")
    t.links.new(tc.outputs["Object"], g.inputs[0])
    e, tr, ad, o = node(t, "ShaderNodeEmission"), node(t, "ShaderNodeBsdfTransparent"), node(t, "ShaderNodeAddShader"), node(t, "ShaderNodeOutputMaterial")
    e.inputs[0].default_value = lin(color); t.links.new(math_(t, "MULTIPLY", math_(t, "POWER", g.outputs[1], 2.), power), e.inputs[1])
    t.links.new(e.outputs[0], ad.inputs[0]); t.links.new(tr.outputs[0], ad.inputs[1]); t.links.new(ad.outputs[0], o.inputs[0])
    me = bpy.data.meshes.new("Glow"); me.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)]); me.materials.append(m)
    ob = link("Glow", me, (x, y, z)); ob.visible_shadow = False
    th = Thing(ob, face_cam=True); th.s.v0 = r; th.flick = flicker * r
    return th


# ================= природа и декорации =================
def ground(mat=None, z=0., x=0, y=40, w=240, d=120):
    return box(x, y, z - .2, w, d, .2, mat or surf("#8DBB55", "grass", 1., "xy", "#A9CE68"), 0, 0)


def water(z=-.5, y=40, w=300, d=120, color="#3E93C4"):
    return box(0, y, z - .2, w, d, .2, surf(color, "water", 1., "xy", "#8FD0E6"), 0, 0)


def cloud_draw(rnd, s=1.):
    n = rnd.randint(5, 7); b = [((i - (n - 1) / 2) * .62 * s, rnd.uniform(.0, .16) * s, (.62 - .10 * abs(i - (n - 1) / 2)) * rnd.uniform(.8, 1.15) * s) for i in range(n)]

    def d(p):
        for col, dx, dz, k in (("#C3D3EA", 0, 0, 1.), ("#FFFFFF", -.05 * s, .10 * s, .93)):
            for x, z, r in b:
                p._add([(a, max(c, -.12 * s)) for a, c in oval(x + dx, z + dz + .2 * s, r * k)], lin(col), lin(col), 0)
    return d


def clouds(n=9, y=70, z=(14, 34), spread=60, size=4., seed=1, drift=.35):
    r = random.Random(seed)
    for i in range(n):
        x = (i + .5) / n * 2 * spread - spread + r.uniform(-3, 3); yy = y + i * .8
        c = flat(cloud_draw(r, size * r.uniform(.7, 1.3)), x, yy, r.uniform(*z)); c.move(0, x + drift * DUR, dur=DUR, ease="linear")


def mountains(y=62, color="#8FA3CC", h=16, spread=80, seed=2, snow=True):
    r = random.Random(seed)

    def d(p):
        x = -spread
        while x < spread:
            w, k = r.uniform(13, 22), h * r.uniform(.55, 1.)
            top = (x + w * r.uniform(.42, .58), k)
            p.shape([(x - 3, -2), top, (x + w + 3, -2)], mixhex(color, "#FFFFFF", r.uniform(0, .12)), 0, dark(color, .18))
            if snow:
                q = .30; a = (top[0] + (x - 3 - top[0]) * q, k + (-2 - k) * q); b = (top[0] + (x + w + 3 - top[0]) * q, k + (-2 - k) * q); m = b[0] - a[0]
                p.shape([a, top, b, (a[0] + m * .78, a[1] + .045 * k), (a[0] + m * .55, a[1] - .05 * k), (a[0] + m * .28, a[1] + .05 * k)], "#F7FAFF", 0, "#C9D6EE")
            x += w * .6
    return flat(d, 0, y, 0)


def hills(y=45, color="#86B65C", h=4., spread=80, seed=3, z=0.):
    r = random.Random(seed); ph = [r.uniform(0, 6) for _ in range(3)]
    top = [(x, h * (.55 + .25 * math.sin(x * .09 + ph[0]) + .2 * math.sin(x * .23 + ph[1]))) for x in range(-spread, spread + 1, 2)]
    return flat(lambda p: p.shape([(-spread, -3)] + top + [(spread, -3)], color, 0, form="flat"), 0, y, z)


def tree(x, y, s=1., color="#5E9E48", seed=None, z=0):
    r = random.Random(seed if seed is not None else round(x * 31 + y * 17))
    b = [(0, 1.75, .62)] + [(.50 * math.cos(a) * r.uniform(.8, 1.1), 1.62 + .42 * math.sin(a), r.uniform(.34, .46)) for a in [i * math.tau / 7 for i in range(7)]]

    def d(p):
        p.push(sx=s)
        p.shape([(-.11, 0), (.11, 0), (.07, 1.3), (-.07, 1.3)], "#8A5A3A", .02)
        for k, q, w in b:
            p._add(oval(k, q, w + .025), lin(dark(color, .6)), lin(INK), 0)
        for c, dx, dz, m in ((dark(color, .22), 0, 0, 1.), (color, -.05, .06, .90), (light(color, .18), -.14, .16, .52)):
            for k, q, w in b:
                p._add(oval(k + dx, q + dz, w * m), lin(c), lin(c), 0)
        p.pop()
    return flat(d, x, y, z, face_cam=True, shadow=True)


def bush(x, y, s=.6, color="#6BAA4C", z=0):
    def d(p):
        p.push(sx=s); b = [(-.5, .22, .34), (0, .36, .46), (.48, .22, .34)]
        for k, q, w in b:
            p._add([(a, max(c, 0)) for a, c in oval(k, q, w + .03)], lin(dark(color, .6)), lin(INK), 0)
        for c, m, dz in ((dark(color, .2), 1., 0), (color, .86, .05)):
            for k, q, w in b:
                p._add([(a - .03, max(e, 0)) for a, e in oval(k, q + dz, w * m)], lin(c), lin(c), 0)
        p.pop()
    return flat(d, x, y, z, face_cam=True, shadow=True)


def tufts(n=60, x=(-8, 8), y=(1, 12), seed=5, colors=("#E8604C", "#F2C14E", "#FFFFFF"), z=0):
    """Травинки и цветы одной сеткой."""
    r = random.Random(seed)
    for k in range(n):
        g = r.uniform(.12, .26); c = r.choice(colors) if r.random() < .4 else None; q = r.uniform(-.05, .05)

        def d(p, g=g, c=c, q=q):
            for a in (-.06, 0, .06):
                p.line(smooth([(a * .3, 0), (a * .6, g * .6), (a + q, g * (1.1 if a == 0 else .8))], False, 3), .022, "#4F8B3C", .8)
            if c:
                p.shape(oval(q, g * 1.15, .045, n=10), c, .008, form="flat")
        flat(d, r.uniform(*x), r.uniform(*y), z, face_cam=True)


def house(x, y, w=3., h=2., color="#F1E3C8", roof="#C2573F", beams="#6E4630", z=0, lit=False):
    """Домик с балками, дверью и двумя окнами."""
    box(x, y, z, w, 2.4, h, color); prism([(-w * .62, 0), (w * .62, 0), (0, h * .75)], y, 2.8, roof, x, z + h, .02)
    f = y - 1.2

    def d(p):
        for k in (-.47, 0, .47):
            p.shape(rect(k * w, h / 2, .11, h), beams, .010)
        p.shape(rect(0, h * .97, w, .12), beams, .010)
        p.shape(rect(0, h * .30, w * .24, h * .6, .04), "#8A5233", .016); p.shape(oval(w * .075, h * .30, .03, n=12), "#F2C14E", .006)
        for k in (-.29, .29):
            p.shape(rect(k * w, h * .58, w * .18, h * .28), "#FFD777" if lit else "#8CC6E0", .018, form="flat")
            p.line([(k * w, h * .44), (k * w, h * .72)], .025); p.line([((k - .09) * w, h * .58), ((k + .09) * w, h * .58)], .025)
    return flat(d, x, f - .03, z)


def castle(x, y, s=1., color="#D8C9E4", roof="#D9564A", z=0):
    def d(p):
        p.push(sx=s); p.shape(rect(0, 1.6, 5, 3.2), color, .04)
        for k in range(6):
            p.shape(rect(-2.2 + k * .88, 3.35, .45, .4), color, .04)
        for k, hh, w in ((-2.6, 5.2, 1.1), (2.6, 4.7, 1.1), (-.8, 6.2, .95), (1., 5.4, .85)):
            p.shape(rect(k, hh / 2, w, hh), light(color, .12), .04); p.shape([(k - w * .68, hh), (k + w * .68, hh), (k, hh + w * 1.7)], roof, .04)
            p.shape(rect(k, hh * .78, .2, .42, .1), "#5B4A78", .02, form="flat")
        p.shape(oval(0, .9, .65, .9, 0, 180) + [(-.65, 0), (.65, 0)], "#5B4A78", .04, form="flat"); p.pop()
    return flat(d, x, y, z)


def banner(x, y, h=3., color="#C73E36", icon=None, z=0, flip=1):
    """Флаг на шесте, ткань колышется. icon(pen) рисует знак в квадрате 1x1."""
    cyl(x, y, z, .035, h + .25, "#7A4B32", line=.010)

    def d(p, t):
        w, H = .85, 1.35
        wv = lambda u, v: (flip * (u * w + .04), h - v * H + .05 * math.sin(t * 3 + u * 4 + x) * u + .02 * math.sin(t * 5 + v * 5) * u)
        e = [wv(i / 8, 0) for i in range(9)] + [wv(1, i / 6) for i in range(1, 7)] + [wv(.5, .80)] + [wv(0, 1 - i / 6) for i in range(0, 7)]
        p.shape(e, color, .014)
        if icon:
            c = wv(.5, .38); p.push(*c, 0, .42); icon(p); p.pop()
    return flat(d, x, y - .04, z, live=True, shadow=True)


def room(w=6., d=5., h=3.4, wall="#C98F62", floor="#9C6238", y=0., trim="#6E4630"):
    """Комната без передней стены: пол, задняя и боковые стены, потолок. y = передний край."""
    ground(surf(floor, "planks", 1., "yx", light(floor, .15)), 0, 0, y + d / 2, w, d)
    box(0, y + d + .1, 0, w, .2, h, wall, .02)
    for k in (-1, 1):
        box(k * (w / 2 + .1), y + d / 2, 0, .2, d, h, wall, .02); box(k * (w / 2 - .06), y + d - .08, 0, .14, .14, h, trim)
    box(0, y + d / 2, h, w + .4, d + .2, .15, trim, .02)
    for k in (-.25, .25):
        box(k * w, y + d - .07, 0, .13, .13, h, trim)
    box(0, y + d - .07, 0, w, .10, .22, trim)


def table(x, y, w=1.5, d=.7, h=.72, color="#A4683B", z=0):
    for a in (-1, 1):
        for b in (-1, 1):
            box(x + a * (w / 2 - .07), y + b * (d / 2 - .07), z, .08, .08, h, dark(color, .2))
    return box(x, y, z + h, w, d, .08, surf(color, "wood", .5, "xy", dark(color, .15)))


def fire(x, y, s=1., z=0):
    """Живой огонь со свечением."""
    def d(p, t):
        for c, k, q in (("#E8502E", 1., 0), ("#FF9A2E", .70, 1.3), ("#FFE27A", .40, 2.1)):
            n = [math.sin(t * (9 + i * 2.1) + i * 2 + q) for i in range(3)]
            p.push(0, .02, 0, s * k)
            p.shape(smooth([(-.20, .02), (-.26, .20), (-.16 + .03 * n[0], .42 + .05 * n[1]), (-.07, .34), (.02 + .04 * n[1], .70 + .08 * n[2]), (.10, .36), (.19 + .03 * n[2], .46 + .05 * n[0]), (.25, .18), (.18, .02)]), c, .010 if k == 1 else 0, form="flat"); p.pop()
    f = flat(d, x, y, z, live=True, face_cam=True); glow(x, y - .1, z + .35 * s, 2.2 * s, "#FF8A30", .55, .10)
    return f


def candle(x, y, z=0, s=1.):
    cyl(x, y, z, .045 * s, .2 * s, "#FFF1D0", line=.008); return fire(x, y - .01, .22 * s, z + .2 * s)


# ================= вещи в руке: рисуются в точке кисти =================
def hold_plank(p, col="#C98B4E"):
    p.shape(rect(0, 0, 1.0, .15, .01), col, .012); p.line([(-.4, .02), (.1, .03)], .010, dark(col)); p.line([(0, -.03), (.4, -.02)], .010, dark(col))


def hold_hammer(p):
    p.shape(rect(0, .16, .05, .52, .02), "#A4683B", .010); p.shape(rect(0, .42, .28, .13, .02), "#8E96A8", .012)


def hold_saw(p):
    p.shape([(.08, -.07), (.75, -.03), (.75, .05), (.08, .09)] + [], "#C9D2DE", .010); p.shape(rect(0, .01, .2, .2, .05), "#A4683B", .012)


def hold_sword(p):
    p.shape([(-.035, .1), (.035, .1), (.035, .82), (0, .92), (-.035, .82)], "#DCE4EE", .010); p.shape(rect(0, .09, .24, .05, .02), "#F2C14E", .010); p.shape(rect(0, -.02, .05, .18, .02), "#7A4B32", .008)


def hold_spear(p):
    p.shape(rect(0, .15, .04, 1.9, .01), "#A4683B", .010); p.shape([(-.07, 1.12), (0, 1.48), (.07, 1.12), (0, 1.04)], "#DCE4EE", .012)


def hold_shield(p, col="#2E9C96"):
    p.shape(oval(0, 0, .36), "#F2C14E", .014, form="ball"); p.shape(oval(0, 0, .30), col, .010, form="ball"); p.shape(oval(0, 0, .11), "#DCE4EE", .010, form="ball")


def hold_scroll(p):
    p.shape(rect(0, .02, .36, .42), "#FBEFD0", .012); [p.line([(-.12, .14 - k * .08), (.12, .14 - k * .08)], .012, "#8A7A66") for k in range(4)]
    for k in (-.2, .24):
        p.shape(rect(0, k, .44, .07, .03), "#E6D2A2", .010)


def hold_coin(p):
    p.shape(oval(0, .06, .10, n=20), "#F2C14E", .012, form="ball"); p.line([(0, .02), (0, .10)], .016, "#A8751E")


def hold_lantern(p):
    p.line([(0, 0), (0, -.1)], .015); p.shape(rect(0, -.24, .18, .24, .04), "#FFD777", .016, form="flat"); p.shape(rect(0, -.10, .2, .05), "#5B4A42", .008); p.shape(rect(0, -.37, .2, .05), "#5B4A42", .008)


def hold_book(p):
    p.shape(rect(0, .04, .34, .42, .02), "#B8433C", .014); p.shape(rect(0, .08, .18, .06), "#F2C14E", .006, form="flat")


# ================= герой =================
FACES = {  # веко 0..1, размер глаза, наклон бровей (минус = злой), высота бровей, рот, взгляд (x, z)
    "neutral": (.22, 1., 0, 0, "line", (0, 0)), "happy": (.12, 1., 6, .02, "smile", (0, 0)), "laugh": (1., 1., 8, .03, "grin", (0, 0)),
    "sad": (.35, 1., 20, .0, "frown", (0, -.3)), "angry": (.38, 1., -22, -.03, "frown", (0, 0)), "shock": (0., 1.28, 10, .06, "o", (0, 0)),
    "think": (.30, 1., -8, .02, "side", (.5, .5)), "smug": (.48, 1., -6, .01, "smirk", (.2, 0)), "worried": (.10, 1.05, 22, .03, "wave", (0, 0)),
    "sleepy": (.72, 1., 4, 0, "line", (0, -.3)), "teeth": (.05, 1.12, 16, .03, "teeth", (0, 0)),
}


class Actor:
    """Плоский герой. look: skin, shirt, kind (tunic robe apron coat), pants, cape, accent,
    hat (none crown captain cap hood helmet bandana), hair (none short long curly bun), hair_color, beard (none mustache goatee full long)."""
    SH, HIP, HEAD = 1.08, .56, 1.42                 # плечи, таз, центр головы

    def __init__(self, x, y, look=None, size=1., dir=0., z=0.):
        self.look = {"skin": "#FBEBD9", "shirt": "#3FA39A", "kind": "tunic", "pants": INK, "cape": None, "accent": "#F2C14E", "hat": "none", "hair": "none", "hair_color": "#4A2C2A", "beard": "none", **(look or {})}
        self.p, self.k, self.dir, self.rot = Track((float(x), float(y), float(z))), size, Track(float(dir)), Track(0.)
        self.faces, self.talk, self.vis, self.sweat, self.held = [(-9, "neutral")], [], [], [], {"l": [], "r": []}
        self.h = {"l": Track((-.36, .60)), "r": Track((.36, .60))}; self.hr = {"l": Track(0.), "r": Track(0.)}
        self.hop, self.free, self.seed = [], {"l": [], "r": []}, random.Random(len(ACTORS) * 7 + 3).uniform(0, 9)
        self.o = link("Actor", bpy.data.meshes.new("Actor")); self.steps = None; ACTORS.append(self)

    # --- команды ---
    def walk(self, t, x, y=None, dur=None, speed=1.5):
        """Идти к x (и y). Сам повернётся, переступает без скольжения. Возвращает время прихода."""
        a = self.p(t); y = a[1] if y is None else y; d = math.hypot(x - a[0], y - a[1]); dur = dur or max(.3, d / speed)
        if abs(x - a[0]) > .2:
            self.dir.to(t - .05, 1. if x > a[0] else -1., .18)
        self.p.to(t, (float(x), float(y), a[2]), dur, "smooth"); return t + dur

    def face(self, t, name, sound=None):
        FACES[name]; self.faces.append((t, name)); self.faces.sort(key=lambda k: k[0])
        if sound:
            sfx(t, sound, .5)
        return self

    def turn(self, t, d, dur=.18):
        """Куда смотрит: -1 влево, 0 на зрителя, 1 вправо."""
        self.dir.to(t, float(d), dur); return self

    def hand(self, t, s, x, z, dur=.28, ease="smooth", rot=None):
        """Рука s ('l' слева на экране, 'r' справа) в точку: x от середины тела, z от земли (плечо 1.08, рука до 0.68 м)."""
        self.h[s].to(t, (float(x), float(z)), dur, ease)
        if rot is not None:
            self.hr[s].to(t, float(rot), dur, ease)
        sx = .20 if s == "r" else -.20
        if math.hypot(x - sx, z - self.SH) > .70:
            CHECKS.append(f"рука {s} в {t:.2f} с не достаёт до точки ({x}, {z})")
        return self

    def rest(self, t, s, dur=.3):
        return self.hand(t, s, -.36 if s == "l" else .36, .60, dur, rot=0)

    def hold(self, t, s, draw, rot=0):
        """Взять вещь: draw(pen), точка 0,0 в кисти. draw=None: отпустить."""
        self.held[s].append((t, draw)); self.held[s].sort(key=lambda k: k[0]); self.hr[s].to(t, float(rot), .01); return self

    def hit(self, t, s, x, z, n=3, gap=.32, up=.28, sound="knock"):
        """Бить молотком n раз в точку x,z, удар ровно в t, t+gap..."""
        e = -1 if x < 0 else 1
        for i in range(n):
            b = t + i * gap
            self.hand(b - gap * .62, s, x + e * .06, z + up, gap * .40, "out", rot=-e * 4); self.hand(b - gap * .2, s, x, z, gap * .2, "in", rot=-e * 52); sfx(b, sound, .6)
        return self

    def say(self, t0, t1):
        self.talk.append((t0, t1)); return self

    def jump(self, t, h=.25, dur=.4):
        self.hop.append((t, h, dur)); sfx(t + dur, "step", .7); return self

    def sweating(self, t, on=True):
        self.sweat.append((t, on)); return self

    def show(self, t, on=True):
        if not self.vis:
            self.vis.append((-9, not on))
        self.vis.append((t, on)); return self

    # --- шаги: стопа стоит на месте, пока тело не уйдёт, потом переступает ---
    def plan(self):
        P = [self.p(f / FPS) for f in range(END + 1)]; k = self.k; home = {"l": -.12 * k, "r": .12 * k}
        ft = {s: {"x": P[0][0] + home[s], "go": None} for s in "lr"}; self.steps, last = [], "r"
        for f in range(END + 1):
            x = P[f][0]; q = P[min(END, f + 1)]; v = (q[0] - x) * FPS; vy = (q[1] - P[f][1]) * FPS; sp = math.hypot(v, vy); row = {}
            busy = [s for s in "lr" if ft[s]["go"]]
            if not busy:
                off = {s: abs(ft[s]["x"] - (x + home[s])) for s in "lr"}; s = max("lr", key=lambda a: off[a]) if abs(v) > .15 or sp < .1 else ("l" if last == "r" else "r")
                if off[s] > (.17 * k if sp > .1 else .05 * k) or (sp > .25 and abs(v) <= .15):
                    n = max(3, round(clamp(.30 / max(.6, sp) * k, .10, .24) * FPS)); e = min(END, f + n + round(n * .45)); last = s
                    ft[s]["go"] = (f, n, ft[s]["x"], P[e][0] + home[s] if sp > .1 else x + home[s], (.10 if sp > .1 else .05) * k * (1 + .5 * min(1, sp / 3)))
            for s in "lr":
                g = ft[s]["go"]; z = 0.
                if g:
                    u = (f - g[0] + 1) / g[1]; ft[s]["x"] = g[2] + (g[3] - g[2]) * EASE["smooth"](min(1, u)); z = g[4] * math.sin(math.pi * min(1, u))
                    if u >= 1:
                        ft[s]["go"] = None
                        if sp > .2 and self.vis == []:
                            SFX.append([round(f / FPS, 3), "step", .22])
                row[s] = ((ft[s]["x"] - x) / k, z / k, bool(g))
            row["v"] = v; self.steps.append(row)
        self.slide = 0.

    def apply(self, t, yaw):
        on = step_at(self.vis, t, True); self.o.hide_render = not on
        if not on:
            return
        x, y, z = self.p(t); lift, sq = 0., 1.
        for a, h, d in self.hop:
            u = (t - a) / d
            if 0 < u < 1:
                lift = 4 * h * u * (1 - u)
            elif 1 <= u < 1.4:
                sq = 1 - .12 * math.sin((u - 1) / .4 * math.pi)
        pen = Pen(); pen.push(0, lift / self.k, 0, 1 + (1 - sq) * .6, sq); self.draw(pen, t, lift); pen.pop(); pen.fill(self.o.data)
        self.o.location = (x, y, z); self.o.scale = (self.k,) * 3; self.o.rotation_euler = (0, math.radians(self.rot(t)), yaw)

    # --- рисунок ---
    def limb(self, p, a, b, l, bend, w=.048, color=INK):
        d = min(math.dist(a, b), l * .999); dx, dz = (b[0] - a[0], b[1] - a[1]) if math.dist(a, b) > 1e-4 else (0, -1e-3); n = math.hypot(dx, dz)
        e = (a[0] + dx / n * d, a[1] + dz / n * d); h = math.sqrt(max(0, (l / 2) ** 2 - (d / 2) ** 2)) * bend
        m = ((a[0] + e[0]) / 2 - dz / n * h, (a[1] + e[1]) / 2 + dx / n * h)
        p.line(smooth([a, ((a[0] + m[0]) / 2, (a[1] + m[1]) / 2), m, ((e[0] + m[0]) / 2, (e[1] + m[1]) / 2), e], False, 5), w, color)
        return e

    def draw(self, p, t, lift=0.):
        L = self.look; fr = min(END, round(t * FPS)); st = self.steps[fr] if self.steps else {"l": (-.12, 0, 0), "r": (.12, 0, 0), "v": 0}
        d = self.dir(t); br = math.sin(t * 2.1 + self.seed); v = clamp(st["v"] / 2.5, -1, 1); go = min(1, abs(st["v"]) / .8)
        sp = abs(st["l"][0] - st["r"][0]); dip = -.05 * clamp((sp - .24) / .4); lean = .05 * v
        hip, sh, hd = (lean * .2, self.HIP + dip), (lean, self.SH + dip + .006 * br), (lean * 1.7 + .012 * math.sin(t * 1.3 + self.seed), self.HEAD + dip + .010 * br)
        robe = L["kind"] == "robe"
        if L["cape"]:
            sw = .05 * math.sin(t * 2.4 + self.seed) - .16 * v
            p.shape(smooth([(sh[0] - .20, sh[1] + .03), (sh[0] + .20, sh[1] + .03), (.33 + sw * .5, .6), (.40 + sw, .10), (.2 + sw, .06), (sw, .10), (-.2 + sw, .06), (-.40 + sw, .10), (-.33 + sw * .5, .6)]), L["cape"], .014)
        if L["hair"] == "long":                                                    # волосы за спиной
            x, z, R = hd[0] - .05 * v, hd[1], .285
            p.shape(smooth([(x - R * .95, z + .1), (x - R * 1.15, z - .25), (x - R * .95 - .06 * v, z - .56), (x + R * .95 - .06 * v, z - .56), (x + R * 1.15, z - .25), (x + R * .95, z + .1), (x, z + R)]), L["hair_color"], .014)
        for s, e in (("l", -1), ("r", 1)):                                        # ноги
            fx, fz, _ = st[s]; fz -= 0 if not lift else .0; b = (d if abs(d) > .3 else e * .5)
            a = self.limb(p, (hip[0] + e * .085, hip[1]), (fx, fz + .035), .542, b, .046, L["pants"]); t_ = d if abs(d) > .25 else e * .7
            p.line([(a[0] - .015 * t_, a[1] - .012), (a[0] + .10 * t_, a[1] - .014 + fz * .15)], .05, L["pants"])
        arms = []
        for s, e in (("l", -1), ("r", 1)):                                        # руки: цель или мах при ходьбе
            hx, hz = self.h[s](t); w = clamp(1 - math.dist((hx, hz), (e * .36, .60)) * 6) * go
            f2 = st["r" if s == "l" else "l"][0]; hx += w * (f2 - (.12 if s == "l" else -.12)) * .7 - w * e * .06; hz += w * .10 * abs(f2) + .008 * br
            arms.append((s, e, hx + lean, hz + dip))
        back = [a for a in arms if a[1] * d < -.3 and abs(d) > .5 and not step_at(self.held[a[0]], t)]
        for a in back:
            self.arm(p, t, a, sh)
        w0, w1 = (.185, .25) if not robe else (.19, .36); z1 = .10 if robe else self.HIP - .10
        sway = -.05 * v + .012 * math.sin(t * 2 + self.seed)
        body = smooth([(sh[0] - w0 * .75, sh[1] + .06), (sh[0] + w0 * .75, sh[1] + .06), (sh[0] + w0 * 1.1, sh[1] - .06), (hip[0] + w1 * .95, (sh[1] + z1) / 2 - .03), (hip[0] + w1 + sway, z1 + .03), (hip[0] + w1 * .8 + sway, z1 - .015), (hip[0] - w1 * .8 + sway, z1 - .015), (hip[0] - w1 + sway, z1 + .03), (hip[0] - w1 * .95, (sh[1] + z1) / 2 - .03), (sh[0] - w0 * 1.1, sh[1] - .06)])
        p.shape(body, L["shirt"], .015); cx = hip[0] + d * .05
        if L["kind"] == "apron":
            p.shape(smooth([(cx - .12, .98 + dip), (cx + .12, .98 + dip), (cx + .19, .80 + dip), (cx + .19, z1 + .04), (cx - .19, z1 + .04), (cx - .19, .80 + dip)], n=4), L["accent"], .011); p.shape(rect(cx, .64 + dip, .17, .12, .02), light(L["accent"], .15), .008)
        elif L["kind"] == "coat":
            p.line([(cx, sh[1]), (cx, z1 + .02)], .014); [p.shape(oval(cx + .06, z, .02, n=10), L["accent"], .006, form="flat") for z in (.92 + dip, .78 + dip, .64 + dip)]
            p.shape([(cx - .13, sh[1] + .05), (cx, sh[1] - .13), (cx + .13, sh[1] + .05)], "#FFF8EC", .009, form="flat")
        else:
            p.shape([(hip[0] - w1 * .97, .69 + dip), (hip[0] + w1 * .97, .69 + dip), (hip[0] + w1 * .99, .63 + dip), (hip[0] - w1 * .99, .63 + dip)], L["accent"], .009)
        self.head(p, t, hd, d)
        for a in arms:
            if a not in back:
                self.arm(p, t, a, sh)

    def arm(self, p, t, a, sh):
        s, e, hx, hz = a; it = step_at(self.held[s], t); r = self.hr[s](t)
        if it:
            p.push(hx, hz, r); it(p); p.pop()
        n = p.layer
        q = self.limb(p, (sh[0] + e * .165, sh[1] - .01), (hx, hz), .68, e if hz < 1.25 else -e * .8)
        p.shape(oval(q[0], q[1], .042, n=14), self.look["skin"], .012, form="ball")

    def head(self, p, t, c, d):
        L = self.look; R = .285; x, z = c; hc = L["hair_color"]; f = d * .085
        if L["hair"] == "bun":
            p.shape(oval(x - f * .8, z + R * 1.12, .12), hc, .014, form="ball")
        if L["hat"] == "hood":
            p.shape(smooth([(x - R * 1.22, z - .16), (x - R * 1.18, z + .14), (x - f, z + R * 1.42), (x + R * 1.18, z + .14), (x + R * 1.22, z - .16), (x + R * .7, z - R * 1.15), (x - R * .7, z - R * 1.15)]), dark(L["shirt"], .12), .015)
        p.shape([(x + a * R, z + b * R * .97) for a, b in oval(0, 0, 1, n=48)], L["skin"], .016, form="ball")
        lid, es, ba, bh, mo, (gx, gz) = FACES[step_at(self.faces, t)]
        ph = (t + self.seed) % 3.3
        if ph < .13 and es < 1.2:
            lid = 1.
        talk = any(a <= t <= b for a, b in self.talk); env = VOICE["env"][min(len(VOICE["env"]) - 1, round(t * FPS))] if VOICE["env"] else .5 + .5 * math.sin(t * 21)
        fx = x + f
        for e in (-1, 1):                                                          # глаза
            near = 1 - .16 * max(0, e * d); ex, ez = fx + e * .105 * (1 - .10 * abs(d)), z + .035; rx, rz = .060 * es * near, .070 * es
            if lid >= .98:
                p.line(smooth([(ex - rx, ez - .005), (ex, ez + (.028 if mo == "grin" else -.02)), (ex + rx, ez - .005)], False, 4), .017)
            else:
                p.shape(oval(ex, ez, rx, rz, n=24), "#FFFFFF", .010, form="flat")
                px, pz = ex + clamp(gx * .35 + d * .5, -.6, .6) * rx * .75, ez + gz * rz * .45 - lid * rz * .25; pr = .027 * (.75 if es > 1.2 else 1)
                p._add(oval(px, pz, pr, n=16), lin(INK), lin(INK), 0); p._add(oval(px - .009, pz + .010, .008, n=8), (1, 1, 1, 1), (1, 1, 1, 1), 0)
                if lid > .02:
                    a = math.degrees(math.asin(clamp(1 - 2 * lid, -1, 1))); top = oval(ex, ez, rx + .011, rz + .011, a, 180 - a, 14)
                    p._add(top, lin(L["skin"]), lin(L["skin"]), 0); p.line([top[0], top[-1]], .015)
                    p.line(top, .010)
            bx, bz = ex + e * .004, ez + .115 + bh + .012 * (es > 1.1); dz = math.tan(math.radians(ba)) * .05
            p.line(smooth([(bx - .058, bz - e * -dz), (bx, bz + .012), (bx + .058, bz + e * -dz)], False, 4), .023, hc if L["hair"] != "none" or L["beard"] != "none" else INK)
        mx, mz = fx + d * .02, z - .125                                            # рот
        if L["beard"] in ("full", "long"):
            b = .30 if L["beard"] == "long" else .06; p.shape(smooth([(x - R * .97, z - .10), (x - .13 + f, mz + .045), (fx, mz + .062), (x + .13 + f, mz + .045), (x + R * .97, z - .10), (x + R * .62, z - R * .95 - b * .4), (fx, z - R * 1.08 - b), (x - R * .62, z - R * .95 - b * .4)]), hc, .013)
        inside = "#7A2433"
        if talk and mo not in ("o", "teeth", "grin"):
            h = .012 + .050 * env; p.shape(oval(mx, mz, .050 + .012 * (1 - env), h, n=20), inside, .011, form="flat")
        elif mo == "o":
            p.shape(oval(mx, mz - .012, .042, .056, n=20), inside, .012, form="flat")
        elif mo == "grin":
            p.shape(oval(mx, mz + .03, .095, .095, 180, 360, 18), inside, .012, form="flat"); p.shape([(mx - .085, mz + .028), (mx + .085, mz + .028), (mx + .075, mz + .004), (mx - .075, mz + .004)], "#FFFFFF", 0, form="flat")
        elif mo == "teeth":
            p.shape(rect(mx, mz, .17, .062, .028), "#FFFFFF", .012, form="flat"); [p.line([(mx + k, mz - .028), (mx + k, mz + .028)], .007) for k in (-.045, 0, .045)]; p.line([(mx - .08, mz), (mx + .08, mz)], .007)
        else:
            c_ = {"line": [(-.05, 0), (0, 0), (.05, 0)], "smile": [(-.07, .022), (0, -.018), (.07, .022)], "frown": [(-.06, -.02), (0, .014), (.06, -.02)], "side": [(-.02, 0), (.02, .004), (.06, -.006)], "smirk": [(-.055, -.006), (.01, -.012), (.07, .024)], "wave": [(-.07, 0), (-.035, .014), (0, -.008), (.035, .014), (.07, 0)]}[mo]
            p.line(smooth([(mx + a, mz + b) for a, b in c_], False, 5), .018)
        if L["beard"] == "mustache":
            p.shape(smooth([(mx, mz + .062), (mx + .06, mz + .058), (mx + .125, mz + .012), (mx + .06, mz + .020), (mx, mz + .034), (mx - .06, mz + .020), (mx - .125, mz + .012), (mx - .06, mz + .058)], n=4), hc, .006, form="flat")
        elif L["beard"] == "goatee":
            p.shape(smooth([(mx - .03, mz - .05), (mx + .03, mz - .05), (mx + .01, mz - .15), (mx - .01, mz - .15)], n=4), hc, .008, form="flat")
        self.hat(p, t, x, z, R, d, f)
        if step_at(self.sweat, t):
            u = (t * 1.1 + self.seed) % 1; p.push(x + R * .80, z + .20 - .20 * u, 0, 1 - .35 * u); p.shape(smooth([(0, .07), (.032, 0), (0, -.034), (-.032, 0)]), "#8FD8F5", .009, form="ball"); p.pop()

    def hat(self, p, t, x, z, R, d, f):
        L, hc = self.look, self.look["hair_color"]; ac = L["accent"]; k = L["hat"]
        if L["hair"] in ("short", "bun", "long") and k in ("none", "bandana"):
            p.shape(smooth([(x - R * 1.01, z + .02), (x - R * .92, z + R * .66), (x - f, z + R * 1.16), (x + R * .92, z + R * .66), (x + R * 1.01, z + .02), (x + R * .82 + f * .4, z + R * .50), (x + f * 1.6 + .04, z + R * .62), (x + f * 1.3 - .06, z + R * .80), (x - R * .80 + f * .4, z + R * .48)], n=5), hc, .013)
        elif L["hair"] == "curly" and k == "none":
            for a in range(15, 181, 15):
                p.shape(oval(x + R * math.cos(math.radians(a)), z + .03 + R * .96 * math.sin(math.radians(a)), .085, n=18), hc, .012, form="ball")
            [p._add(oval(x + R * .86 * math.cos(math.radians(a)), z + .03 + R * .86 * math.sin(math.radians(a)), .075, n=14), lin(hc), lin(hc), 0) for a in range(15, 181, 15)]
        if k == "crown":
            b, n = z + R * .62, 5; w = R * .86; top = []
            for i in range(n):
                a = x - w + 2 * w * i / n; top += [(a, b + .10), (a + w / n, b + .25)]
            p.shape([(x - w, b)] + top + [(x + w, b + .10), (x + w, b)], ac, .014); [p.shape(oval(x - w + 2 * w * (i + .5) / n, b + .262, .022, n=10), "#FFFFFF", .007, form="flat") for i in range(n)]
            [p.shape(oval(x + q * w, b + .05, .020, n=10), c, .006, form="flat") for q, c in ((-.5, "#D9433F"), (0, "#3C7FD0"), (.5, "#D9433F"))]
        elif k == "captain":
            b = z + R * .52; p.shape(smooth([(x - R * 1.0, b + .04), (x - R * 1.15, b + .24), (x, b + .33), (x + R * 1.15, b + .24), (x + R * 1.0, b + .04)], n=5), "#FFFFFF", .014); p.shape(rect(x, b + .045, R * 1.95, .10, .02), "#25365C", .012)
            p.shape(smooth([(x - R * .80 + f, b), (x + R * .80 + f, b), (x + R * .5 + f * 2, b - .07), (x - R * .5 + f * 2, b - .07)], n=4), "#1D2745", .010, form="flat"); p.shape(oval(x + f, b + .12, .045, n=16), ac, .010, form="ball")
        elif k == "cap":
            b = z + R * .45; p.shape(smooth([(x - R * 1.02, b), (x - R * .85, b + .19), (x, b + .28), (x + R * .85, b + .19), (x + R * 1.02, b)], n=5), ac, .014); q = d if abs(d) > .2 else 1
            p.shape(smooth([(x + q * R * .1, b + .01), (x + q * R * 1.45, b - .02), (x + q * R * 1.35, b - .065), (x + q * R * .1, b - .045)], n=4), dark(ac, .25), .012, form="flat")
        elif k == "helmet":
            b = z + R * .30; p.shape([(x + a * R * 1.08, b + c * R * 1.0) for a, c in oval(0, 0, 1, 1, 0, 180)], "#A9B4C6", .014, form="ball"); p.shape(rect(x, b, R * 2.3, .065, .02), "#7C879C", .011); p.shape(rect(x + f * 1.4, b - .06, .05, .15, .02), "#7C879C", .010)
        elif k == "bandana":
            b = z + R * .38; p.shape(smooth([(x - R * 1.0, b), (x - R * .82, b + .17), (x, b + .23), (x + R * .82, b + .17), (x + R * 1.0, b), (x, b + .05)], n=5), ac, .013); w = .02 * math.sin(t * 5 + self.seed); s = -1 if d > 0 else 1
            p.shape([(x + s * R * .95, b + .04), (x + s * R * 1.42, b + .05 + w), (x + s * R * 1.30, b - .10 + w)], ac, .012)
        elif k == "hood":
            p.shape(oval(x, z, R * 1.10, R * 1.10, 20, 160, 24) + oval(x + f * .5, z - .02, R * .88, R * .90, 20, 160, 24)[::-1], L["shirt"], .012)


def crowd(looks, x, y, n=40, seed=8, size=.95, dir=0., hold=None, z=0.):
    """Толпа: x=(от, до), y=(от, до). Лёгкие копии, слегка подпрыгивают."""
    r = random.Random(seed); ms = []
    for i, L in enumerate(looks):
        for j in range(2):
            a = Actor(0, 0, L); ACTORS.remove(a); a.dir.v0 = float(dir); a.faces = [(-9, r.choice(("neutral", "happy", "angry") if j else ("neutral",)))]
            if hold:
                a.held["r"] = [(-9, hold)]; a.h["r"].v0 = (.34, .85)
            a.seed = 1 + i + j; p = Pen(); a.draw(p, 1.); p.fill(a.o.data); ms.append(a.o.data); bpy.data.objects.remove(a.o)
    rows = max(1, round(math.sqrt(n * (y[1] - y[0] + .01) / (x[1] - x[0] + .01)))); per = math.ceil(n / rows); out = []
    for k in range(n):
        q, c = divmod(k, per); X = x[0] + (c + .5 + r.uniform(-.2, .2)) / per * (x[1] - x[0]); Y = y[0] + (q + r.uniform(0, .3)) / rows * (y[1] - y[0])
        o = link("Crowd", r.choice(ms), (X, Y, z)); th = Thing(o, face_cam=True); th.s.v0 = size * r.uniform(.92, 1.06); th.bob = r.uniform(0, 6); out.append(th)
    return out


# ================= вспышки и значки =================
def fx(kind, t, x, y, z, s=1., dur=.6, color=None):
    """poof (облачко), spark (искры), stars (звёздочка), lines (удар)."""
    r = random.Random(round(t * 100) + round(x * 10)); b = [(r.uniform(0, 360), r.uniform(.5, 1), r.uniform(.6, 1.2)) for _ in range(9)]

    def d(p, T):
        u = (T - t) / dur
        if not 0 <= u < 1:
            return
        for i, (a, q, w) in enumerate(b):
            a = math.radians(i * 40 + a * .08); R = s * q * EASE["out"](u) * .7
            if kind == "poof":
                k = .16 * w * s * (1 - u) ** .7 * min(1, u * 8 + .4); p.shape(oval(R * math.cos(a), R * .7 * math.sin(a), k, n=18), color or "#F4E9DD", .010, form="ball")
            elif kind == "spark":
                k = s * .05 * w * (1 - u); X, Z = R * math.cos(a) * 1.2, R * math.sin(a) * 1.2 - .5 * u * u * s; p.shape([(X - k, Z), (X, Z + k * 2), (X + k, Z), (X, Z - k * 2)], color or "#FFD95A", .006, form="flat")
            elif kind == "lines":
                p.line([(math.cos(a) * s * (.35 + .4 * u), math.sin(a) * s * (.35 + .4 * u)), (math.cos(a) * s * (.45 + .5 * min(1, u * 1.6)), math.sin(a) * s * (.45 + .5 * min(1, u * 1.6)))], .035 * s * (1 - u), color or "#FFFFFF")
        if kind == "stars":
            k = s * .5 * math.sin(math.pi * u); p.push(0, 0, 40 * u); p.shape([(k * (1 if i % 2 == 0 else .22) * math.cos(i * math.pi / 4), k * (1 if i % 2 == 0 else .22) * math.sin(i * math.pi / 4)) for i in range(8)], color or "#FFFFFF", 0, form="flat"); p.pop()
    return flat(d, x, y, z, live=True, face_cam=True)


def mark(s, t, actor, color="#F2C14E", size=.5, until=None):
    """Знак ? или ! над головой героя."""
    x, y, z = actor.p(t); zz = z + (2.30 if actor.look["hat"] in ("captain", "crown") else 2.08) * actor.k
    a, b = text(s, x + .02, y - .10, zz - .02, size, INK), text(s, x, y - .14, zz, size, color)
    for q in (a, b):
        q.pop(t, sound="pop" if q is b else None)
        if until:
            q.show(until, False)
    return b


# ================= свет, небо, камера =================
MOODS = {  # оттенок, дымка, её сила, небо сверху, небо у горизонта
    "day": ("#FFFFFF", "#CBE2F0", .75, "#3F8FDC", "#D3EEFA"), "morning": ("#FFF0DC", "#F6DFC6", .75, "#78B4E0", "#FFE3BE"),
    "sunset": ("#FFCFA6", "#F2A876", .80, "#6A5BB0", "#FFB26B"), "night": ("#7482C4", "#2C3474", .80, "#141A48", "#3E4C9C"), "indoor": ("#E8C4AC", "#6A4250", .30, "#241A2A", "#3A2630"),
}
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 3.4; sun.data.angle = 0; sc.collection.objects.link(sun)
sun.rotation_euler = Vector((.62, .42, -.70)).to_track_quat("-Z", "Y").to_euler()
wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
WT = wd.node_tree; WT.nodes.clear()
_tc, _sp, _lp = node(WT, "ShaderNodeTexCoord"), node(WT, "ShaderNodeSeparateXYZ"), node(WT, "ShaderNodeLightPath")
STOP, SBOT = node(WT, "ShaderNodeRGB"), node(WT, "ShaderNodeRGB")
WT.links.new(_tc.outputs["Generated"], _sp.inputs[0])
_g = math_(WT, "POWER", math_(WT, "MINIMUM", math_(WT, "MAXIMUM", math_(WT, "MULTIPLY", _sp.outputs[2], 1.9), 0.), 1.), .75)
_b1, _b2, _m, _wo = node(WT, "ShaderNodeBackground"), node(WT, "ShaderNodeBackground"), node(WT, "ShaderNodeMixShader"), node(WT, "ShaderNodeOutputWorld")
WT.links.new(mixc(WT, _g, SBOT.outputs[0], STOP.outputs[0]), _b2.inputs[0]); _b1.inputs[0].default_value = (1, 1, 1, 1); _b1.inputs[1].default_value = .04
WT.links.new(_lp.outputs["Is Camera Ray"], _m.inputs[0]); WT.links.new(_b1.outputs[0], _m.inputs[1]); WT.links.new(_b2.outputs[0], _m.inputs[2]); WT.links.new(_m.outputs[0], _wo.inputs[0])
MOOD_T = Track(tuple([0.] * 13)); cam_o = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam_o); sc.camera = cam_o


def mood(t, name, fade=0.):
    """Время суток: day morning sunset night indoor. fade: за сколько секунд сменить."""
    a, b, c, d, e = MOODS[name]; v = lin(a)[:3] + lin(b)[:3] + (c,) + lin(d)[:3] + lin(e)[:3]
    if t <= 0:
        MOOD_T.v0 = v
    else:
        MOOD_T.to(t, v, fade)


def cam(t, x, z, w, y=0., dist=8., yaw=0., pitch=6., roll=0., cut=False):
    """Точка камеры: смотрит в (x, y, z), там видно w метров в ширину; dist: издалека или вблизи; yaw вбок, pitch сверху.
    Между точками летит плавно. cut=True: склейка. Постоять: две одинаковые точки."""
    CAM.append((t, (float(x), float(y), float(z), math.log(w), float(dist), float(yaw), float(pitch), float(roll)), cut))


def cam_at(t):
    seg, K = [], sorted(CAM, key=lambda k: k[0])
    for k in K:
        if k[2] and k[0] <= t + 1e-6:
            seg = []
        elif k[2]:
            break
        seg.append(k)
    if len(seg) == 1 or t <= seg[0][0]:
        return seg[0][1]
    if t >= seg[-1][0]:
        return seg[-1][1]
    i = next(j for j in range(len(seg) - 1) if seg[j][0] <= t <= seg[j + 1][0]); r = []
    sl = lambda j, c: (seg[j + 1][1][c] - seg[j][1][c]) / max(1e-6, seg[j + 1][0] - seg[j][0])
    for c in range(8):                                                             # сплайн без перелётов
        def tan(j):
            if j == 0 or j == len(seg) - 1:
                return 0.
            a, b = sl(j - 1, c), sl(j, c)
            return 0. if a * b <= 0 else 2 * a * b / (a + b)
        h = seg[i + 1][0] - seg[i][0]; u = (t - seg[i][0]) / h; p, q = seg[i][1][c], seg[i + 1][1][c]
        r.append((2 * u ** 3 - 3 * u * u + 1) * p + (u ** 3 - 2 * u * u + u) * h * tan(i) + (3 * u * u - 2 * u ** 3) * q + (u ** 3 - u * u) * h * tan(i + 1))
    return r


SHAKE = []


def shake(t, k=.06, dur=.35):
    SHAKE.append((t, k, dur))


def frame(scene, *_):
    t = (scene.frame_current - 1) / FPS
    v = MOOD_T(t)
    for n, a in ((TINT, v[:3]), (HAZE, v[3:6]), (STOP, v[7:10]), (SBOT, v[10:13])):
        n.outputs[0].default_value = (*a, 1)
    HAMT.outputs[0].default_value = v[6]
    x, y, z, lw, dist, yaw, pitch, roll = cam_at(t); w = math.exp(lw)
    a, b = math.radians(yaw), math.radians(pitch)
    at = Vector((x + .006 * w * math.sin(t * .9), y, z + .005 * w * math.sin(t * 1.23 + 1)))
    for t0, k, d in SHAKE:
        if t0 <= t < t0 + d:
            u = (1 - (t - t0) / d) ** 2 * k; at += Vector((math.sin(t * 71) * u, 0, math.cos(t * 83) * u))
    pos = at + Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * dist
    cam_o.location = pos; cam_o.rotation_euler = ((at - pos).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    cam_o.data.lens = 36 * dist / w
    for th in THINGS:
        th.apply(t, a)
        if hasattr(th, "words"):
            s = step_at(th.words, t)
            if th.o.data.body != s:
                th.o.data.body = s
        if hasattr(th, "flick"):
            k = th.s(t) + th.flick * (math.sin(t * 13 + th.p.v0[0]) + .6 * math.sin(t * 23)); th.o.scale = (k, k, k)
        if hasattr(th, "bob"):
            th.o.location.z += .035 * abs(math.sin(t * 2.6 + th.bob))
    for ac in ACTORS:
        ac.apply(t, a)


def check():
    """Что видно в цифрах: герои в кадре, друг в друге, стопы."""
    for ac in ACTORS:
        ac.plan()
        for f in range(1, END + 1):                                                # опорная стопа не должна ехать
            for s in "lr":
                a, b = ac.steps[f - 1], ac.steps[f]
                if not a[s][2] and not b[s][2]:
                    ac.slide = max(ac.slide, abs((ac.p(f / FPS)[0] + b[s][0] * ac.k) - (ac.p((f - 1) / FPS)[0] + a[s][0] * ac.k)))
    bad = set()
    for f in range(0, END, 5):
        t = f / FPS
        for i, a in enumerate(ACTORS):
            for j, b in enumerate(ACTORS[:i]):
                if step_at(a.vis, t, True) and step_at(b.vis, t, True):
                    p, q = a.p(t), b.p(t)
                    if abs(p[0] - q[0]) < .45 and abs(p[1] - q[1]) < .12 and (i, j) not in bad:
                        bad.add((i, j)); CHECKS.append(f"герои {j + 1} и {i + 1} стоят друг в друге в {t:.1f} с")
    if not CAM or min(k[0] for k in CAM) > 0:
        CHECKS.append("нет камеры в момент 0")
    print("CHECK стопы скользят, см за кадр: %.2f (норма 0)" % (100 * max([a.slide for a in ACTORS] or [0])))
    for c in CHECKS:
        print("CHECK ПРОВЕРЬ:", c)


def play():
    if MOOD_T.v0[0] == 0:
        mood(0, "day")
    check()
    with open(os.path.join(OUT, "sfx.json"), "w", encoding="utf-8") as fh:
        json.dump(SFX, fh)
    cam_o.data.sensor_fit = "HORIZONTAL"; cam_o.data.sensor_width = 36; cam_o.data.clip_start = .25; cam_o.data.clip_end = 400
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.view_settings.view_transform = "Standard"; sc.render.fps = FPS
    sc.eevee.taa_render_samples = 24 if MODE == "final" else 8
    rd = sc.render; rd.use_lock_interface = True; rd.image_settings.file_format = "PNG"; rd.image_settings.compression = 15
    rd.resolution_x, rd.resolution_y = (1080, 1920) if TALL else (1920, 1080)
    rd.resolution_percentage = {"final": 100, "preview": 50}.get(MODE, 42)
    bpy.app.handlers.frame_change_pre.append(frame)
    d = os.path.join(OUT, "sheet" if MODE == "sheet" else "frames"); os.makedirs(d, exist_ok=True)
    if MODE == "sheet":
        for x in os.listdir(d):
            os.remove(os.path.join(d, x))
        for s in WHAT.split(","):
            f = clamp(round(float(s) * FPS) + 1, 1, END); sc.frame_set(f); rd.filepath = os.path.join(d, f"s_{(f - 1) / FPS:06.2f}.png"); bpy.ops.render.render(write_still=True)
    else:
        a, b = map(int, WHAT.split("-")); sc.frame_start, sc.frame_end = a, b; rd.filepath = os.path.join(d, "f_#####"); t0 = time.time()
        bpy.ops.render.render(animation=True); print("CHECK рендер %.2f с на кадр" % ((time.time() - t0) / (b - a + 1)))
