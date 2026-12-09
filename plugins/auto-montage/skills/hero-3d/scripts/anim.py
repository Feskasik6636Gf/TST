"""Бег, удар по камню, лицо. Запускает hero3d.py: OUT scene.json режим кадры.
Режим: sheet 10,50,86 (мелкие кадры) | preview 1-150 | final 1-64,65-108"""
import bpy, bmesh, json, math, os, sys, random, time
from mathutils import Vector, Matrix, Quaternion
A = sys.argv[sys.argv.index("--") + 1:]
OUT, MODE, WHAT = A[0], A[2], A[3]
with open(A[1], encoding="utf-8-sig") as fh:
    CFG = json.load(fh)
TALL = CFG.get("format") == "9:16"
sc = bpy.context.scene
rig, hero = bpy.data.objects["Rig"], bpy.data.objects["Hero"]
cam, sun = bpy.data.objects["Cam"], bpy.data.objects["Sun"]
FPS = 30                                     # план 1: 1..E1 бег, план 2: ..E2 удар, план 3: ..END лицо
E1 = round(CFG.get("run_sec", 64 / 30) * FPS); E2 = E1 + 44; END = E2 + round(CFG.get("face_sec", 1.4) * FPS)
sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, END
B = rig.data.bones
PRE = "mixamorig:"
REST = {b.name[len(PRE):]: b.matrix_local.copy() for b in B}
PAR = {b.name[len(PRE):]: (b.parent.name[len(PRE):] if b.parent else None) for b in B}
LEN = {b.name[len(PRE):]: b.length for b in B}
ORDER = []
def walk(b):
    ORDER.append(b.name[len(PRE):])
    for c in b.children:
        walk(c)
for b in B:
    if not b.parent:
        walk(b)
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"
SOLE = rig["sole"]
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
R = lambda a, ax: Matrix.Rotation(math.radians(a), 3, ax)


def clamp(x, a=0., b=1.):
    return max(a, min(b, x))


def ss(x, a=0., b=1.):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def eul(p=0, r=0, y=0):
    """наклон вперёд, вбок, поворот (градусы)"""
    return R(y, "Z") @ R(r, "Y") @ R(p, "X")


def about(M, rot, at=None):
    at = at or M.to_translation()
    return Matrix.Translation(at) @ rot.to_4x4() @ Matrix.Translation(-at) @ M


def aim(M, d):
    """Повернуть кость так, чтобы она смотрела в d, без лишнего кручения."""
    y = M.to_3x3().col[1].normalized()
    return about(M, y.rotation_difference(d.normalized()).to_matrix())


def ik(root, target, l1, l2, pole):
    d = target - root
    L = clamp(d.length, abs(l1 - l2) + .01, (l1 + l2) * .998)
    u = d.normalized()
    a = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(0, l1 * l1 - a * a))
    p = (pole - u * pole.dot(u)).normalized()
    k = root + u * a + p * h
    return k, root + u * L


def pose(f, q):
    """q: параметры позы -> ключи всех костей на кадре f."""
    M = {}
    for n in ORDER:
        p = PAR[n]
        m = M[p] @ REST[p].inverted() @ REST[n] if p else REST[n].copy()
        side = "Left" if n.startswith("Left") else "Right" if n.startswith("Right") else None
        k = n[len(side):] if side else n
        s = 1 if side == "Left" else -1
        if n == "Hips":
            m = about(m, q["hips_rot"]); m.translation = q["hips"]
        elif n in ("Spine", "Spine1", "Spine2"):
            m = about(m, eul(*[v / 3 for v in q["spine"]]))
        elif n == "Neck":
            m = about(m, eul(*[v * .4 for v in q["head"]]))
        elif n == "Head":
            m = about(m, eul(*[v * .6 for v in q["head"]]))
        elif k == "Shoulder":
            sw = q.get("shoulder" + side, (0, 0))          # вперёд, вверх
            m = about(m, M["Spine2"].to_3x3() @ REST["Spine2"].to_3x3().inverted() @ R(-s * sw[0], "Z") @ R(-s * sw[1], "Y") @ REST["Spine2"].to_3x3() @ M["Spine2"].to_3x3().inverted())
        elif k == "Arm":
            hand = q.get("hand" + side)
            chest = (M["Spine2"] @ REST["Spine2"].inverted()).to_3x3()
            if hand is not None:
                elbow, end = ik(m.to_translation(), hand, LEN[n], LEN[side + "ForeArm"], chest @ q.get("pole" + side, Vector((s * .6, .3, -1))))
                m = aim(m, elbow - m.to_translation()); q["_el" + side] = end
            else:
                th, ab, _, _ = q["arm" + side]
                m = aim(m, chest @ (R(-s * ab, "Y") @ (R(th, "X") @ Vector((0, 0, -1)))))
                q["_up" + side] = chest
        elif k == "ForeArm":
            if q.get("hand" + side) is not None:
                m = aim(m, q["_el" + side] - m.to_translation())
            else:
                th, ab, bend, inw = q["arm" + side]
                d = R(-s * ab, "Y") @ (R(th - bend, "X") @ Vector((0, 0, -1)))
                m = aim(m, q["_up" + side] @ (R(s * -inw, "Z") @ d))
        elif k == "Hand":
            fa = M[side + "ForeArm"].to_3x3().col[1].normalized()
            m = about(m, m.to_3x3().col[1].normalized().rotation_difference(fa).to_matrix())
            m = about(m, Matrix.Rotation(math.radians(q.get("roll" + side, 0)), 3, fa))
        elif k.startswith("Hand") and q.get("fist", 1) > 0:
            c = q.get("fist", 1)
            ax = REST[n].to_3x3().inverted() @ Vector((0, 0, 1))
            loc = m.to_3x3()
            if "Thumb" in k:
                ang = {"1": 18, "2": 30, "3": 35}[k[-1]] * c
            else:
                ang = {"1": 78, "2": 95, "3": 70}[k[-1]] * c
            # ось сгиба: поперёк пальца и нормали ладони
            hm = M[side + "Hand"].to_3x3()
            fin = loc.col[1].normalized()
            idx = (REST[side + "HandIndex1"].to_translation() - REST[side + "HandPinky1"].to_translation()).normalized()
            across = (hm @ REST[side + "Hand"].to_3x3().inverted() @ idx).normalized()
            m = about(m, Matrix.Rotation(math.radians(ang * s * FING), 3, across))
        elif k == "UpLeg":
            an, pitch, yaw, toe = q["foot" + side]
            fwd = q["hips_rot"] @ Vector((s * .10, -1, 0))
            kn, end = ik(m.to_translation(), an, LEN[n], LEN[side + "Leg"], q.get("knee" + side, fwd))
            m = aim(m, kn - m.to_translation()); q["_an" + side] = end
        elif k == "Leg":
            m = aim(m, q["_an" + side] - m.to_translation())
        elif k == "Foot":
            an, pitch, yaw, toe = q["foot" + side]
            m = Matrix.Translation(m.to_translation()) @ (R(yaw, "Z") @ R(pitch, "X") @ REST[n].to_3x3()).to_4x4()
        elif k == "ToeBase":
            an, pitch, yaw, toe = q["foot" + side]
            m = Matrix.Translation(m.to_translation()) @ (R(yaw, "Z") @ R(pitch - toe, "X") @ REST[n].to_3x3()).to_4x4()
        M[n] = m
        par = M[p] @ REST[p].inverted() @ REST[n] if p else REST[n]
        basis = par.inverted() @ m
        pb = rig.pose.bones[PRE + n]
        loc, rot, _ = basis.decompose()
        if n in LASTQ and LASTQ[n].dot(rot) < 0:
            rot.negate()
        LASTQ[n] = rot.copy()
        pb.rotation_quaternion = rot
        pb.keyframe_insert("rotation_quaternion", frame=f)
        if n == "Hips":
            pb.location = loc; pb.keyframe_insert("location", frame=f)
    return M


LASTQ, FING = {}, 1
AN = {s: REST[s + "Foot"].to_translation() for s in ("Left", "Right")}
BALL = {s: REST[s + "ToeBase"].to_translation() for s in ("Left", "Right")}


def ankle_from_ball(side, ball, pitch, yaw=0):
    """Голеностоп, когда носок стоит на земле в точке ball, а пятка поднята на pitch."""
    return ball + R(yaw, "Z") @ (R(pitch, "X") @ (AN[side] - BALL[side]))


# ================= ПЛАН 1: БЕГ =================
V, TS, DUTY = 6.6, 17, .25                   # м/с, кадров на два шага, доля опоры
DIST = V * TS / FPS                          # путь за цикл


def stance(side, p):
    """p 0..DUTY: носок неподвижен в мире, в системе героя едет назад со скоростью бега."""
    b = BALL[side].copy()
    b.x *= .55
    b.y = -.50 + DIST * p
    pitch = -6 * (1 - ss(p, 0, .05)) + 58 * ss(p, .10, DUTY)
    return ankle_from_ball(side, b, max(0, pitch)), max(0, pitch), max(0, pitch) * .95


SW = [(.38, .66, .52, 96), (.50, .40, .74, 104), (.64, -.08, .70, 70), (.79, -.50, .50, 22), (.92, -.60, .20, -4)]


def foot(side, p):
    p %= 1
    if p <= DUTY:
        an, pit, toe = stance(side, p)
        return an, pit, 0, toe
    a, pa, ta = stance(side, DUTY); b, pb, _ = stance(side, 0)
    K = [(DUTY, a.y, a.z, pa)] + SW + [(1., b.y, b.z, pb)]
    for i in range(len(K) - 1):
        if K[i][0] <= p <= K[i + 1][0]:
            k0, k1 = K[i], K[i + 1]
            h = k1[0] - k0[0]; t = (p - k0[0]) / h
            r = []
            for c in (1, 2, 3):
                def tan(j):
                    if j == 0:
                        return DIST if c == 1 else (stance(side, DUTY)[0].z - stance(side, DUTY - .01)[0].z) / .01 if c == 2 else 260
                    if j == len(K) - 1:
                        return DIST if c == 1 else 0
                    return (K[j + 1][c] - K[j - 1][c]) / (K[j + 1][0] - K[j - 1][0])
                r.append((2 * t ** 3 - 3 * t * t + 1) * k0[c] + (t ** 3 - 2 * t * t + t) * h * tan(i) + (-2 * t ** 3 + 3 * t * t) * k1[c] + (t ** 3 - t * t) * h * tan(i + 1))
            return Vector((a.x, r[0], r[1])), r[2], 0, ta * (1 - ss(p, DUTY, .36))


def run(p):
    c = math.cos(math.tau * (p - .10))          # +1: левая нога впереди-внизу
    bounce = .040 * math.cos(math.tau * 2 * (p - .375))
    yaw = 10 * math.cos(math.tau * (p + .02))
    q = {"hips": Vector((0, 0, 1.035 + bounce)), "hips_rot": eul(12, 3 * math.sin(math.tau * p), -yaw),
         "spine": (17 + 2 * math.cos(math.tau * 2 * p), -3 * math.sin(math.tau * p), yaw * 2.3), "head": (-21 - 2 * math.cos(math.tau * 2 * (p - .05)), 0, -yaw * 1.25), "fist": 1}
    for s, k in (("Left", 1), ("Right", -1)):
        sw = k * c                               # рука против ноги
        th = 12 + 50 * sw
        q["arm" + s] = (th, 15 + 5 * abs(sw), 86 + 6 * -sw, 8 + 8 * max(0, -sw))
        q["foot" + s] = foot(s, p if s == "Left" else p + .5)
    return q


START = Vector((0, 11.0 + V * (E1 - 64) / FPS, 0))   # длиннее бег: старт дальше, финиш там же
SLIDE, PREV = [], {}
for f in range(1, E1 + 1):
    t = f - 1
    M = pose(f, run(t / TS + .1))
    for s_ in ("Left", "Right"):
        pp = (t / TS + .1 + (0 if s_ == "Left" else .5)) % 1
        w_ = M[s_ + "ToeBase"].to_translation() + START + Vector((0, -V * t / FPS, 0))
        if pp <= DUTY:
            if s_ in PREV:
                SLIDE.append((w_ - PREV[s_]).length * 100)
            PREV[s_] = w_
        else:
            PREV.pop(s_, None)
    rig.location = START + Vector((0, -V * t / FPS, -SOLE)); rig.keyframe_insert("location", frame=f)
print("CHECK стопа скользит за кадр, см: %.2f (норма до 0.30) %s" % (max(SLIDE), "ок" if max(SLIDE) <= .3 else "ПЛОХО"))
XRUN = START.y - V * (E1 - 1) / FPS

# ================= ПЛАН 2: УДАР =================
STONE = Vector((0, -15.0, 0)); FACE_Y = STONE.y + .62       # передняя грань камня
HIT = 21                                                    # кадр удара внутри плана
OFF = Vector((0, FACE_Y + .98, -SOLE))
CONT = Vector((-.10, FACE_Y - OFF.y + .112, 1.42))          # где кисть в момент контакта (в системе героя)


def cur(t, keys):
    """Плавная кривая по ключам (время, значение); 'ease' хранится в третьем поле: 1 = резкий разгон."""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = u ** 2.2 if len(b) > 2 and b[2] == "in" else 1 - (1 - u) ** 2.6 if len(b) > 2 else u * u * (3 - 2 * u)
            return a[1] + (b[1] - a[1]) * u
    return keys[-1][1]


def punch(i):
    H = HIT
    w = lambda *k: cur(i, k)
    br = math.sin(i * .25) * .006
    hy = w((0, .26), (H - 7, .30), (H, -.10, "in"), (H + 4, -.10), (H + 16, .02))
    hz = w((0, .97), (H - 7, .90), (H, .93, "in"), (H + 4, .92), (H + 16, .97)) + br
    yaw_h = w((0, -38), (H - 7, -52), (H, 28, "in"), (H + 4, 28), (H + 16, 10))     # таз закручивается и раскручивается первым
    yaw_s = w((0, -14), (H - 7, -30), (H - 2, -24), (H, 26, "out"), (H + 4, 28), (H + 16, 6))
    lean = w((0, 6), (H - 7, 2), (H, 17, "in"), (H + 4, 18), (H + 16, 9))
    q = {"hips": Vector((0, hy, hz)), "hips_rot": eul(4, 0, yaw_h), "spine": (lean, 0, yaw_s),
         "head": (w((0, -6), (H, -16), (H + 16, -8)), 0, -(yaw_h + yaw_s) * .86), "fist": 1}
    # правый кулак: у подбородка -> назад -> прямо в камень -> чуть назад
    a, b_, c = Vector((-.26, .10, 1.33)), Vector((-.46, .52, 1.36)), CONT
    u1, u2 = ss(i, 0, H - 7), clamp((i - (H - 5)) / 5.) ** 1.9
    hand = a.lerp(b_, u1).lerp(c, u2)
    hand += Vector((0, 0, .05)) * math.sin(math.pi * clamp(u2))
    back = ss(i, H + 4, H + 17)
    hand = hand.lerp(Vector((-.30, -.14, 1.22)), back)
    q["handRight"] = hand; q["poleRight"] = Vector((-1, .35, -.45)); q["rollRight"] = -55 * ss(u2, .3, 1) * (1 - back)
    q["shoulderRight"] = (w((0, -6), (H - 7, -16), (H, 24, "in"), (H + 4, 24), (H + 17, 4)), 4)
    # левая прикрывает, потом резко к поясу: противовес
    l0, l1 = Vector((.16, -.30, 1.44)), Vector((.36, .10, 1.12))
    q["handLeft"] = l0.lerp(l1, ss(i, H - 6, H)).lerp(Vector((.30, -.16, 1.20)), back); q["poleLeft"] = Vector((1, .2, -.8))
    # ноги: левая впереди стоит, правая проворачивается на носке
    lb = Vector((.17, -.50, BALL["Left"].z)); rb = Vector((-.22, .52, BALL["Right"].z))
    pr = w((0, 12), (H - 7, 6), (H, 46, "in"), (H + 4, 46), (H + 16, 30)); yr = w((0, -50), (H - 7, -55), (H, -8, "in"), (H + 16, -14))
    q["footLeft"] = (ankle_from_ball("Left", lb, 0, -8), 0, -8, 0)
    q["footRight"] = (ankle_from_ball("Right", rb, pr, yr), pr, yr, pr)
    return q


chk = None
for f in range(E1 + 1, E2 + 1):
    i = f - E1 - 1
    if i > HIT:                                  # задержка на ударе: 3 кадра тело почти стоит
        i = HIT + max(0, i - HIT - 3) + min(i - HIT, 3) * .15
    q = punch(i); M = pose(f, q)
    if f == E1 + 1 + HIT:
        tip = min((M[f"RightHand{x}{k}"] @ Vector((0, LEN[f"RightHand{x}{k}"], 0))).y for x in ("Index", "Middle") for k in (1, 2))
        chk = tip + OFF.y - FACE_Y
    j = f - E1 - 1
    rig.location = OFF + Vector((0, 1.25 * (1 - clamp(j / 10.)) ** 2.2, 0)); rig.keyframe_insert("location", frame=f)
print("CHECK кулак до камня, см: %.1f (норма от -2 до 1) %s" % (chk * 100, "ок" if -.02 <= chk <= .01 else "ПЛОХО"))

# ================= ПЛАН 3: ЛИЦО =================
for f in range(E2 + 1, END + 1):
    i = f - E2 - 1
    q = punch(HIT + 17)
    br = math.sin(i / FPS * math.tau * 1.1)
    turn = ss(i, 13, 22)
    q["spine"] = (9 + br * 1.6, 0, 4); q["hips"] = q["hips"] + Vector((0, 0, br * .004))
    q["head"] = (cur(i, [(0, 10), (9, 12), (19, -5), (42, -7)]) + br * .8, 5 * turn, -(10 + 4) * .86 + 17 * turn)
    q["shoulderRight"] = (4, 4 + br * 2.5); q["shoulderLeft"] = (0, br * 2.5)
    pose(f, q)
    rig.location = OFF; rig.keyframe_insert("location", frame=f)

# ---------- мимика ----------
kb = hero.data.shape_keys.key_blocks


def face(f, **k):
    for x in kb[1:]:
        x.value = 0
    for n, v in k.items():
        n = n.replace("_", "-")
        for z in ([n] if n in kb else [n.replace("LR", "left"), n.replace("LR", "right")]):
            kb[z].value = v
    for x in kb[1:]:
        x.keyframe_insert("value", frame=f)


EFFORT = dict(eyebrows_LR_down=1.5, mouth_open=.18, mouth_retraction=.5, nose_LR_elevation=.5)
YELL = dict(eyebrows_LR_down=2.4, mouth_open=.95, mouth_retraction=.8, mouth_upward_retraction=.9, nose_LR_elevation=1.2, nose_LR_dilatation=1)
GLARE = dict(eyebrows_LR_down=2.4, eye_LR_slit=.2, mouth_compression=.5, nose_LR_dilatation=.9)
SMIRK = dict(eyebrows_left_up=2.3, eyebrows_right_down=1.5, mouth_corner_puller=.95, eye_LR_slit=.1)
SHOCK = dict(eyebrows_LR_up=2, eyebrows_LR_inner_up=1, eye_LR_opened_up=1.5, mouth_open=.8)
LAST = {"smirk": SMIRK, "angry": GLARE, "yell": YELL, "surprise": SHOCK}[CFG.get("emotion", "smirk")]
BL = dict(eye_LR_closure=1.0)
if CFG.get("emotion") in ("yell", "surprise"):     # крупный открытый рот: зубы видны куском, поэтому рот просто тёмный
    for n_ in ("Teeth", "Tongue"):
        next(x for x in bpy.data.materials[n_].node_tree.nodes if x.type == "EMISSION").inputs[0].default_value = (.042, .005, .014, 1)
face(1, **EFFORT); face(E1 + HIT - 8, **EFFORT); face(E1 + HIT - 2, **YELL); face(E2 - 14, **YELL); face(E2 - 4, **GLARE)
face(E2 + 1, **GLARE); face(E2 + 12, **GLARE); face(E2 + 15, **{**GLARE, **BL}); face(E2 + 16, **{**GLARE, **BL}); face(E2 + 19, **GLARE)
face(E2 + 23, **LAST)
for b_ in range(E2 + 62, END - 6, 50):            # длинный план: моргает ещё
    face(b_, **LAST); face(b_ + 2, **{**LAST, **BL}); face(b_ + 3, **{**LAST, **BL}); face(b_ + 6, **LAST)
face(END, **LAST)
for s in "lr":                                 # взгляд: вниз на камень -> в камеру
    e = bpy.data.objects["Eye_" + s]
    e.rotation_mode = "XYZ"
    for f, v in ((1, (0, 0)), (E2 + 1, (14, 4)), (E2 + 14, (14, 4)), (E2 + 17, (-2, -10)), (END, (-2, -10))):
        e.rotation_euler = (math.radians(v[0]), 0, math.radians(v[1])); e.keyframe_insert("rotation_euler", frame=f)


# ================= СТАДИОН =================
def lin(x):
    return tuple(((int(x[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (1,)


def mat(name, base, shade=None, noise=None, flat=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    n = lambda k: t.nodes.new(k)
    em, o = n("ShaderNodeEmission"), n("ShaderNodeOutputMaterial")
    t.links.new(em.outputs[0], o.inputs[0])
    if flat:
        em.inputs[0].default_value = lin(base); return m
    d, s, r, x = n("ShaderNodeBsdfDiffuse"), n("ShaderNodeShaderToRGB"), n("ShaderNodeValToRGB"), n("ShaderNodeMix")
    d.inputs[0].default_value = (1, 1, 1, 1); r.color_ramp.interpolation = "CONSTANT"
    r.color_ramp.elements[1].position = .33
    x.data_type = "RGBA"; x.inputs[6].default_value = lin(shade or base); x.inputs[7].default_value = lin(base)
    t.links.new(d.outputs[0], s.inputs[0]); t.links.new(s.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], x.inputs[0])
    out = x.outputs[2]
    if noise:                                     # крупные мазки второго цвета
        g, v, c, y = n("ShaderNodeNewGeometry"), n("ShaderNodeTexNoise"), n("ShaderNodeValToRGB"), n("ShaderNodeMix")
        v.inputs["Scale"].default_value = noise[1]; c.color_ramp.interpolation = "CONSTANT"; c.color_ramp.elements[1].position = noise[2]
        y.data_type = "RGBA"; y.blend_type = "MULTIPLY"; y.inputs[7].default_value = lin(noise[0])
        t.links.new(g.outputs["Position"], v.inputs["Vector"]); t.links.new(v.outputs[0], c.inputs[0]); t.links.new(c.outputs[0], y.inputs[0]); t.links.new(out, y.inputs[6])
        out = y.outputs[2]
    t.links.new(out, em.inputs[0])
    return m


def box(name, c, s, m, bevel=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    d = bpy.data.meshes.new(name); bm.to_mesh(d); bm.free(); d.materials.append(m)
    o = bpy.data.objects.new(name, d); o.location = c; sc.collection.objects.link(o)
    return o


LINE = bpy.data.materials["Line"]


def shell(o, w=.012):
    k = o.copy(); k.data = o.data.copy(); k.name = o.name + "_line"; sc.collection.objects.link(k)
    k.data.materials.clear(); k.data.materials.append(LINE)
    d = k.modifiers.new("L", "DISPLACE"); d.strength = w; d.mid_level = 0; k.visible_shadow = False
    return k


track = mat("Track", "#D9694A", "#8C3B45", ("#F0D8D0", 1.6, .55)); grass = mat("Grass", "#6DB84A", "#3C7A48", ("#D4E6B0", 1.1, .52))
white = mat("White", "#FBF6EC", "#B9AEC6")
box("Grass", (0, -10, -.06), (160, 160, .1), grass)
box("Track", (0, -10, -.045), (8.6, 120, .1), track)
for i in range(-3, 5):
    box(f"Lane{i}", ((i - .5) * 1.22, -10, .0065), (.055, 120, .004), white)
# трибуны по обе стороны: ступени + зрители-точки
random.seed(2)
seat = [mat("S1", "#3F6FB5", "#27407A"), mat("S2", "#5A8ACB", "#34539A")]
CROWD = [mat("C%d" % i, c, flat=True) for i, c in enumerate(("#E8604C", "#F2C14E", "#FBF6EC", "#35B5A2", "#E7A77C", "#7A5BA6"))]
for sx in (-1, 1):
    for st in range(9):
        box(f"Tier{sx}{st}", (sx * (13.5 + st * 1.3), -12, .7 + st * .75), (1.35, 110, .8), seat[st % 2])
    for ci, cm in enumerate(CROWD):
        bm = bmesh.new()
        for st in range(9):
            for k in range(62):
                if random.random() < .82:
                    y = -66 + random.random() * 108
                    c = Vector((sx * (13.4 + st * 1.3), y, 1.1 + st * .75 + .28 + random.random() * .1))
                    r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.17, matrix=Matrix.Translation(c + Vector((0, 0, .34))))
                    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((.3, .42, .5, 1)))
        d = bpy.data.meshes.new("Crowd"); bm.to_mesh(d); bm.free(); d.materials.append(cm)
        o = bpy.data.objects.new(f"Crowd{sx}{ci}", d); sc.collection.objects.link(o)
        for f in range(1, END + 8, 7):           # трибуны прыгают вразнобой
            o.location.z = .10 * ((f // 7 + ci) % 2); o.keyframe_insert("location", index=2, frame=f)
    for k in range(5):
        box(f"Pole{sx}{k}", (sx * 26, -60 + k * 24, 7), (.35, .35, 14), white)
        box(f"Lamp{sx}{k}", (sx * 25.8, -60 + k * 24, 14.4), (.5, 3.2, 1.6), white)
# небо: градиент + облака
w = sc.world.node_tree
bg = w.nodes["Background"]
tc, sep, rp = w.nodes.new("ShaderNodeTexCoord"), w.nodes.new("ShaderNodeSeparateXYZ"), w.nodes.new("ShaderNodeValToRGB")
rp.color_ramp.elements[0].color = lin("#CDEBFA"); rp.color_ramp.elements[1].color = lin("#2E86D8"); rp.color_ramp.elements[1].position = .55
lp, bg2, mx = w.nodes.new("ShaderNodeLightPath"), w.nodes.new("ShaderNodeBackground"), w.nodes.new("ShaderNodeMixShader")
w.links.new(tc.outputs["Generated"], sep.inputs[0]); w.links.new(sep.outputs[2], rp.inputs[0]); w.links.new(rp.outputs[0], bg2.inputs[0])
bg2.inputs[1].default_value = 1
w.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); w.links.new(bg.outputs[0], mx.inputs[1]); w.links.new(bg2.outputs[0], mx.inputs[2])
w.links.new(mx.outputs[0], next(n for n in w.nodes if n.type == "OUTPUT_WORLD").inputs[0])
cloud = mat("Cloud", "#FBFDFF", flat=True)
for k in range(15):
    a = k / 15 * math.tau + random.uniform(-.1, .1)
    c = Vector((math.cos(a) * 130, math.sin(a) * 130 - 10, random.uniform(30, 62)))
    bm = bmesh.new()
    for j in range(9):
        g = (j - 4) * 4.2
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=(6.2 - abs(j - 4) * .9) * random.uniform(.75, 1.15), matrix=Matrix.Translation((g * -math.sin(a), g * math.cos(a), random.uniform(0, 1.6))))
    for v in bm.verts:
        v.co.z = max(v.co.z, -1.2)
    d = bpy.data.meshes.new("Cloud"); bm.to_mesh(d); bm.free(); d.materials.append(cloud)
    for p in d.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(f"Cloud{k}", d); o.location = c; sc.collection.objects.link(o); o.visible_shadow = False

# ---------- камень: целый до удара, после удара куски ----------
rock, dark = mat("Rock", "#9C93A8", "#554C6B", ("#D6CEDD", 3.2, .56)), mat("Crack", "#2A2036", flat=True)
random.seed(11)
NX, NZ, SZ = 3, 5, (1.35, 1.24, 2.25)
HF = E1 + 1 + HIT
gx = [[(ix / NX - .5) * SZ[0] + (0 if ix in (0, NX) else random.uniform(-.13, .13)) for iz in range(NZ + 1)] for ix in range(NX + 1)]
gz = [[iz / NZ * SZ[2] + (0 if iz in (0, NZ) else random.uniform(-.12, .12)) for iz in range(NZ + 1)] for ix in range(NX + 1)]
whole = box("Stone", STONE + Vector((0, 0, SZ[2] / 2)), SZ, rock, .07); wl = shell(whole, .008)
imp = Vector((CONT.x, FACE_Y, CONT.z))
for ix in range(NX):
    for iz in range(NZ):
        co = [(gx[a][c], gz[a][c]) for a, c in ((ix, iz), (ix + 1, iz), (ix + 1, iz + 1), (ix, iz + 1))]
        ctr = Vector((sum(c[0] for c in co) / 4, 0, sum(c[1] for c in co) / 4))
        bm = bmesh.new()
        fr = [bm.verts.new((c[0] - ctr.x, SZ[1] / 2 + random.uniform(-.03, .03), c[1] - ctr.z)) for c in co]
        bk = [bm.verts.new((c[0] - ctr.x, -SZ[1] / 2, c[1] - ctr.z)) for c in co]
        bm.faces.new(fr); bm.faces.new(bk[::-1])
        for j in range(4):
            bm.faces.new((fr[j], bk[j], bk[(j + 1) % 4], fr[(j + 1) % 4]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.018, segments=1, affect="EDGES")
        d = bpy.data.meshes.new("Chunk"); bm.to_mesh(d); bm.free(); d.materials.append(rock)
        o = bpy.data.objects.new(f"Chunk{ix}{iz}", d); sc.collection.objects.link(o)
        l = shell(o, .011)
        p0 = STONE + ctr
        dv = p0 - imp; dist = Vector((dv.x, 0, dv.z)).length
        pw = 5.8 / (1 + 1.5 * dist)
        vel = Vector((dv.x * 2.6 + random.uniform(-.4, .4), -pw * random.uniform(.9, 1.2), dv.z * 2.0 + 1.4 + random.uniform(0, .9)))
        spin = Vector([random.uniform(-5, 5) for _ in range(3)])
        delay = 3 + int(dist * 2.2)                # сначала трещины, потом разлёт от точки удара
        pos, v, rot, half = p0.copy(), vel.copy(), Vector(), .17
        for f in range(HF, E2 + 1):
            n = f - HF
            if n > delay:
                v.z -= 9.8 / FPS; pos += v / FPS; rot += spin / FPS
                if pos.z < half and v.z < 0:
                    pos.z = half; v.z *= -.22; v.x *= .55; v.y *= .55; spin *= .4
            for k in (o, l):
                k.location = pos; k.rotation_euler = rot
                k.keyframe_insert("location", frame=f); k.keyframe_insert("rotation_euler", frame=f)
        for k in (o, l):
            for f, hid in ((1, True), (HF, False)):
                k.hide_render = hid; k.keyframe_insert("hide_render", frame=f)
for k in (whole, wl):
    for f, hid in ((1, False), (HF, True)):
        k.hide_render = hid; k.keyframe_insert("hide_render", frame=f)
# пыль от удара: мультяшные клубы
dust = mat("Dust", "#EFE4E6", flat=True); dust2 = mat("Dust2", "#CDBCCB", flat=True)
for k in range(44):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    d = bpy.data.meshes.new("Puff"); bm.to_mesh(d); bm.free(); d.materials.append(dust if k % 3 else dust2)
    for p in d.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(f"Puff{k}", d); sc.collection.objects.link(o); o.visible_shadow = False
    a = random.uniform(0, math.tau); sp = random.uniform(1.0, 3.6); sz = random.uniform(.07, .20)
    for n in range(0, 30, 2):
        t = n / FPS; r_ = sp * (1 - math.exp(-3.2 * t)) / 3.2 * 1.9
        o.location = imp + Vector((math.cos(a) * r_, .10 + r_ * .22 * (k % 4), math.sin(a) * r_ * .8 + .15 * t))
        o.location.z = max(.1, o.location.z)
        s_ = sz * min(1, n / 3 + .2) * max(0, 1 - (n / 27) ** 2); o.scale = (s_, s_, s_)
        o.keyframe_insert("location", frame=HF + n); o.keyframe_insert("scale", frame=HF + n)
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=HF - 1); o.keyframe_insert("scale", frame=1)
    for f in range(E2 + 1, HF + 30):               # в план с лицом пыль не залетает
        o.keyframe_insert("scale", frame=f)
star = mat("Star", "#FFFFFF", flat=True); star2 = mat("Star2", "#FFD84A", flat=True)
for zi, (mt, R0) in enumerate(((star2, .62), (star, .42))):
    bm = bmesh.new(); pts = []
    for j in range(22):
        a = j / 22 * math.tau; rr = R0 * ((1.0 + .35 * math.sin(j * 2.3)) if j % 2 else .42)
        pts.append(bm.verts.new((0, rr * math.cos(a), rr * math.sin(a))))
    bm.faces.new(pts)
    d = bpy.data.meshes.new("Star"); bm.to_mesh(d); bm.free(); d.materials.append(mt)
    o = bpy.data.objects.new(f"Star{zi}", d); sc.collection.objects.link(o); o.visible_shadow = False
    o.location = imp + Vector((-.16 - .02 * zi, .05, 0)); o.rotation_euler = (0, 0, math.radians(-16))
    for f, k in ((1, 0), (HF - 1, 0), (HF, .75), (HF + 1, 1.25), (HF + 3, 1.0), (HF + 5, 0)):
        o.scale = (k, k, k); o.keyframe_insert("scale", frame=f)
# пыль из-под ног при торможении
for k in range(36):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    d = bpy.data.meshes.new("Skid"); bm.to_mesh(d); bm.free(); d.materials.append(dust)
    for p in d.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(f"Skid{k}", d); sc.collection.objects.link(o); o.visible_shadow = False
    f0 = E1 + 1 + k // 6; sd_ = 1 if k % 2 else -1
    y0 = OFF.y + (-.50 if sd_ > 0 else .52) + 1.25 * (1 - clamp((k // 6) / 10.)) ** 2.2
    vx, vz, sz = random.uniform(-.6, .6), random.uniform(.5, 1.3), random.uniform(.05, .11)
    for n in range(0, 17, 2):
        t = n / FPS
        o.location = (.18 * sd_ + vx * t, y0 - 1.1 * t, .05 + vz * t - 1.2 * t * t); q_ = sz * (.6 + n / 12) * max(0, 1 - n / 16)
        o.scale = (q_, q_, q_); o.keyframe_insert("location", frame=f0 + n); o.keyframe_insert("scale", frame=f0 + n)
    for f in (1, E1):
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f)
# пыль из-под ног в беге
for st in range(2 * E1 // TS + 2):
    side = "Left" if st % 2 == 0 else "Right"
    off = (.0 if side == "Left" else .5) + st // 2
    f0 = (off + DUTY - .1 + .02) * TS + 1
    if not 1 < f0 < E1:
        continue
    by = START.y - V * (f0 - 1) / FPS - .50 + DIST * DUTY
    for k in range(5):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        d = bpy.data.meshes.new("Step"); bm.to_mesh(d); bm.free(); d.materials.append(dust)
        for p in d.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(f"Step{st}{k}", d); sc.collection.objects.link(o); o.visible_shadow = False
        vx, vz, sz = random.uniform(-.5, .5), random.uniform(.5, 1.5), random.uniform(.035, .075)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f0 - 1)
        for n in range(0, 15, 2):
            t = n / FPS
            o.location = Vector(((.07 if side == "Left" else -.07) + vx * t, by + 1.4 * t, .04 + vz * t - 1.6 * t * t)); s_ = sz * max(0, 1 - n / 14) * (1.2 if n else .5)
            o.scale = (s_, s_, s_); o.keyframe_insert("location", frame=f0 + n); o.keyframe_insert("scale", frame=f0 + n)

# ================= КАМЕРА =================
cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"
TLENS = 1.75, 1.16, 1.50                     # 9:16: во сколько раз приблизить каждый план


def camkey(f, loc, at, lens, roll=0):
    cam.location = loc; cam.data.lens = lens = lens * ((TLENS[0] if f <= E1 else TLENS[1] if f <= E2 else TLENS[2]) if TALL else 1)
    q = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_mode = "QUATERNION"
    if f > 1 and cam.rotation_quaternion.dot(q) < 0:
        q.negate()
    cam.rotation_quaternion = q
    for k in ("location", "rotation_quaternion"):
        cam.keyframe_insert(k, frame=f)
    cam.data.keyframe_insert("lens", frame=f)


for f in range(1, END + 1):
    if f <= E1:                                    # едем рядом и чуть впереди, герой весь в кадре
        u = (f - 1) / (E1 - 1); hy = START.y - V * (f - 1) / FPS
        a = math.radians(-62 + 34 * ss(u))         # сбоку -> спереди
        d = 3.75 - .75 * ss(u)
        loc = Vector((math.sin(-a) * d, hy - math.cos(a) * d, .62 + .25 * u + .012 * math.sin(f * 1.1)))
        camkey(f, loc, (0, hy - .10, .98), 30, 2.5)
    elif f <= E2:                                  # низко, сбоку-сзади камня, на ударе толчок
        i = f - E1 - 1
        k = max(0, 1 - (i - HIT) / 13) if i >= HIT else 0
        sh = Vector((math.sin(i * 2.9), math.cos(i * 3.7), math.sin(i * 4.3))) * .045 * k * k
        u = ss(i, 0, HIT - 2); z = ss(i, HIT, HIT + 22)
        loc = Vector((-4.7 + .55 * u - .35 * z, FACE_Y + 1.75 + .25 * u + .2 * z, .78 + .10 * z)) + sh
        side = .40 + .55 * (1 - ss(i, 0, 14)) if TALL else 0     # 9:16: смотрим ближе к герою
        camkey(f, loc, Vector((0, FACE_Y + .42 - .30 * z + side, 1.08)) + sh, 36 + 4 * u - 5 * z, -3 * u + 3 * z)
    else:
        i = f - E2 - 1; u = ss(i, 0, 42)
        hd = OFF + Vector((0, .02, 0)) + Vector((0, -.16, 1.70))
        camkey(f, hd + Vector((.34 - .10 * u, -1.12 + .20 * u, -.10)), hd + Vector((.10, 0, -.085)), 50, 0)
for f, r_ in ((1, (52, 0, 35)), (E1, (52, 0, 35)), (E1 + 1, (48, 0, -38)), (E2, (48, 0, -38)), (E2 + 1, (54, 0, 42)), (END, (54, 0, 42))):
    sun.rotation_euler = [math.radians(v) for v in r_]; sun.keyframe_insert("rotation_euler", frame=f)
# толщина контура: в крупном плане тоньше
for o in bpy.data.objects:
    if o.name in ("Hero_line", "HairMesh_line", "Shoe_Left_line", "Shoe_Right_line"):
        m = o.modifiers["Line"]; b0 = m.strength
        for f, k in ((1, 1.9), (E1, 1.9), (E1 + 1, 1.5), (E2, 1.5), (E2 + 1, .62), (END, .62)):
            m.strength = b0 * k; m.keyframe_insert("strength", frame=f)
# все ключи стыков планов: без плавного перелёта через склейку
for act in bpy.data.actions:
    try:
        curves = [c for l in act.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
    except AttributeError:
        curves = act.fcurves
    for c in curves:
        for k in c.keyframe_points:
            k.interpolation = "CONSTANT" if c.data_path == "hide_render" else "LINEAR" if c.data_path.startswith(("pose", "location", "rotation_q", "lens")) else "BEZIER"
            if round(k.co.x) in (E1, E2):
                k.interpolation = "CONSTANT"

# ================= РЕНДЕР =================
rd = sc.render
rd.image_settings.file_format = "PNG"
sc.eevee.taa_render_samples = 32 if MODE == "final" else 12
rd.resolution_x, rd.resolution_y = (1080, 1920) if TALL else (1920, 1080)
rd.resolution_percentage = 100 if MODE == "final" else 50 if MODE == "preview" else 34
if MODE in ("final", "preview"):
    d = os.path.join(OUT, "final"); os.makedirs(d, exist_ok=True)
    for x in os.listdir(d):
        os.remove(os.path.join(d, x))
    rd.filepath = os.path.join(d, "f_####")
    t0, n = time.time(), 0
    for r_ in WHAT.split(","):
        sc.frame_start, sc.frame_end = map(int, r_.split("-"))
        n += sc.frame_end - sc.frame_start + 1
        bpy.ops.render.render(animation=True)
    print("CHECK рендер %.2f с на кадр" % ((time.time() - t0) / n))
else:
    d = os.path.join(OUT, "sheet"); os.makedirs(d, exist_ok=True)
    for x in os.listdir(d):
        os.remove(os.path.join(d, x))
    for f in map(int, WHAT.split(",")):
        sc.frame_set(f); rd.filepath = os.path.join(d, f"s_{f:04d}.png"); bpy.ops.render.render(write_still=True)
